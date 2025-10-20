"""Memory Resource Guard Extension (T-P1-019)

Мониторинг роста TF-IDF матрицы и рекомендации по параметрам.
"""

import logging

logger = logging.getLogger('ontogen.memory.resource_guard')


def check_tfidf_matrix_size(tfidf_matrix, tfidf_ids: list, threshold: int = 1_000_000) -> dict:
    """Проверяет размер TF-IDF матрицы и возвращает рекомендации.
    
    Args:
        tfidf_matrix: scipy sparse matrix или None
        tfidf_ids: список ID документов в индексе
        threshold: порог product(features*docs) для предупреждения
        
    Returns:
        dict с полями: exceeded (bool), product (int), docs (int), features (int), 
                      recommendation (str|None)
    """
    result = {
        'exceeded': False,
        'product': 0,
        'docs': 0,
        'features': 0,
        'recommendation': None
    }
    
    if tfidf_matrix is None:
        return result
    
    try:
        docs = len(tfidf_ids)
        features = tfidf_matrix.shape[1] if hasattr(tfidf_matrix, 'shape') else 0
        product = docs * features
        
        result['docs'] = docs
        result['features'] = features
        result['product'] = product
        
        if product > threshold:
            result['exceeded'] = True
            result['recommendation'] = (
                f"TF-IDF matrix large: {docs} docs × {features} features = {product:,}. "
                f"Consider: MEMORY_TFIDF_MAX_DOCS={min(docs//2, 5000)}, "
                f"MEMORY_TFIDF_MAX_FEATURES={min(features//2, 2048)}"
            )
    except Exception as e:
        logger.debug(f"check_tfidf_matrix_size error: {e}")
    
    return result


def emit_tfidf_trim_suggestion(memory_instance):
    """Проверяет TF-IDF матрицу и логирует event memory.tfidf.trim.suggest при превышении.
    
    Args:
        memory_instance: экземпляр Memory с атрибутами _tfidf_matrix и _tfidf_ids
    """
    try:
        matrix = getattr(memory_instance, '_tfidf_matrix', None)
        ids = getattr(memory_instance, '_tfidf_ids', [])
        
        if matrix is None:
            return
        
        # Читаем порог из config или используем дефолт
        try:
            from config import MEMORY_TFIDF_TRIM_THRESHOLD
            threshold = int(MEMORY_TFIDF_TRIM_THRESHOLD)
        except Exception:
            threshold = 1_000_000
        
        result = check_tfidf_matrix_size(matrix, ids, threshold)
        
        if result['exceeded']:
            try:
                from src.core.logging_bootstrap import get_logger
                log = get_logger()
                log.warning(
                    'memory.tfidf.trim.suggest',
                    docs=result['docs'],
                    features=result['features'],
                    product=result['product'],
                    threshold=threshold,
                    recommendation=result['recommendation']
                )
            except Exception:
                logger.warning(
                    f"memory.tfidf.trim.suggest: {result['recommendation']}"
                )
    except Exception as e:
        logger.debug(f"emit_tfidf_trim_suggestion error: {e}")
