import os
import sys
import logging

# Runtime path bootstrap strategy (updated 2025-10):
# We add the top-level 'src' directory to sys.path so that the package layout
# `src.core` (with its internal relative imports like `from .brain import Brain`)
# resolves correctly. The previous approach added only `src/core` and then did
# `import core`, which loaded `core.py` as a top-level module (NOT a package),
# breaking all relative imports (`from .brain import Brain`) with
# "attempted relative import with no known parent package".
# We keep a fallback to the legacy behavior just in case, but primary path is src/.
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_PATH = os.path.join(ROOT, "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

# (Optional) legacy fallback: retain ability to import top-level modules that were
# previously injected when only src/core was added.
LEGACY_CORE_PATH = os.path.join(SRC_PATH, "core")

def main():
    # import and run the project main (core.py defines main())
    try:
        # configure logging early (legacy bootstrap; will migrate fully to logging_bootstrap later)
        from config import DEBUG
        os.makedirs('logs', exist_ok=True)
        level = logging.DEBUG if DEBUG else logging.INFO
        from logging.handlers import RotatingFileHandler
        log_path = os.path.join('logs', 'ontogen.log')
        rotating = RotatingFileHandler(log_path, maxBytes=10 * 1024 * 1024, backupCount=7, encoding='utf-8')
        logging.basicConfig(
            level=level,
            format='%(asctime)s %(levelname)s %(name)s: %(message)s',
            handlers=[
                logging.StreamHandler(),
                rotating
            ]
        )
        try:
            from src.core.logging_bootstrap import get_logger as _get_struct_logger  # type: ignore
            _struct_log = _get_struct_logger()
        except Exception:
            _struct_log = logging.getLogger('ontogen.runner')
        # --- Early config validation (P1 stability) ---
        try:
            from src.core.config_validation import validate_config  # type: ignore
            adjustments = validate_config(logger=_struct_log)
            if adjustments:
                _struct_log.info('config.validation.applied', adjustments=adjustments)
            else:
                _struct_log.debug('config.validation.clean')
        except Exception:
            logging.getLogger('ontogen.runner').warning('config.validation.failed', exc_info=True)
        # Preferred: import packaged core module so relative imports work.
        try:
            from src.core import core as core  # type: ignore
        except Exception:
            # Fallback: emulate legacy path hack (add core directory directly and retry)
            if LEGACY_CORE_PATH not in sys.path:
                sys.path.insert(0, LEGACY_CORE_PATH)
            import core  # type: ignore
    except Exception as e:
        logging.getLogger('ontogen.runner').error('import.core_failed', exc_info=True)
        raise

    # If core exposes OntogenSystem, we can start it with safe-mode according to config
    from config import START_IN_SAFE
    if hasattr(core, 'OntogenSystem'):
        system = core.OntogenSystem()
        if START_IN_SAFE:
            try:
                system.enable_safe_mode('start_in_safe')
            except Exception:
                logging.getLogger('ontogen.runner').warning('safe_mode.enable_failed', exc_info=True)
        try:
            system.run()
        finally:
            # Graceful shutdown: попытаться закрыть память (фоновые потоки TF-IDF/watchdog)
            try:
                if hasattr(system, 'memory') and hasattr(system.memory, 'close'):
                    system.memory.close()
                    logging.getLogger('ontogen.runner').info('memory.closed')
            except Exception:
                logging.getLogger('ontogen.runner').warning('memory.close_failed', exc_info=True)
            # Global shutdown registry execution (captures any additional hooks)
            try:
                from src.core.shutdown_registry import run_shutdown  # type: ignore
                run_shutdown(logger=logging.getLogger('ontogen.runner'))
            except Exception:
                logging.getLogger('ontogen.runner').warning('shutdown.registry_failed', exc_info=True)
    elif hasattr(core, 'main'):
        core.main()
    else:
        logging.getLogger('ontogen.runner').warning('core.main_missing')

if __name__ == '__main__':
    main()
