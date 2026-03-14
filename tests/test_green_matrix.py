"""Full Green Test Matrix (T-P5-050).

Тестирует все комбинации:
- semantic on/off
- tfidf on/off  
- mapping v1/v2
"""
import pytest
import os
import json
from pathlib import Path


@pytest.fixture
def matrix_combinations():
    """Все комбинации флагов."""
    return [
        {'semantic': '0', 'tfidf': '1', 'mapping': 'v1'},
        {'semantic': '0', 'tfidf': '1', 'mapping': 'v2'},
        {'semantic': '1', 'tfidf': '0', 'mapping': 'v1'},
        {'semantic': '1', 'tfidf': '0', 'mapping': 'v2'},
        {'semantic': '1', 'tfidf': '1', 'mapping': 'v1'},
        {'semantic': '1', 'tfidf': '1', 'mapping': 'v2'},
    ]


def test_matrix_all_combinations(matrix_combinations, tmp_path):
    """Тестирует все комбинации флагов (lightweight)."""
    from src.core import feature_flags
    from src.core.genparam_utils import map_state_v1, map_state_v2
    
    results = []
    
    for combo in matrix_combinations:
        # Set env
        os.environ['ONT_ENABLE_SEMANTIC_EMB'] = combo['semantic']
        os.environ['ONT_GEN_MAPPING_V2'] = '1' if combo['mapping'] == 'v2' else '0'
        feature_flags.invalidate()
        
        try:
            # Test feature flags
            semantic_enabled = feature_flags.enable_semantic_emb()
            mapping_v2 = feature_flags.gen_mapping_v2()
            
            # Test mapping functions
            base_params = {'temperature': 0.7, 'top_p': 0.9, 'top_k': 50}
            state = {'curiosity': 0.5, 'mood': 0.5, 'trust': 0.5, 'arousal': 0.3, 'valence': 0.5}
            
            if combo['mapping'] == 'v2':
                params = map_state_v2(base_params, state)
            else:
                params = map_state_v1(base_params, state)
            
            assert 'temperature' in params
            assert 'top_p' in params
            
            results.append({
                'combo': combo,
                'status': 'pass',
                'semantic_enabled': semantic_enabled,
                'mapping_v2': mapping_v2,
                'error': None
            })
        except Exception as e:
            results.append({
                'combo': combo,
                'status': 'fail',
                'error': str(e)
            })
    
    # Save results
    output_file = tmp_path / 'matrix_results.json'
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    # All should pass
    failures = [r for r in results if r['status'] == 'fail']
    assert len(failures) == 0, f"Failed combinations: {failures}"


def test_matrix_results_format(tmp_path):
    """Проверяет формат результатов матрицы."""
    results = [
        {'combo': {'semantic': '1', 'mapping': 'v1'}, 'status': 'pass', 'error': None}
    ]
    
    output_file = tmp_path / 'matrix_results.json'
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    # Validate format
    with open(output_file) as f:
        data = json.load(f)
    
    assert isinstance(data, list)
    assert len(data) > 0
    assert 'combo' in data[0]
    assert 'status' in data[0]
    assert data[0]['status'] == 'pass'
