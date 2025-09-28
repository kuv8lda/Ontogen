import os
import csv
import json
import tempfile


def append_metrics_summary(path, row_dict, header=None):
    """Append a row_dict to CSV at path atomically. Creates file with header if missing.

    row_dict: mapping of column->value (values should be JSON-serializable)
    header: optional list of column names; if not provided, headers are taken from row_dict keys
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_header = not os.path.exists(path)
    # ensure header order
    if header is None:
        header = list(row_dict.keys())
    # write to temp file then append to target to reduce corruption risk
    tmp_fd, tmp_path = tempfile.mkstemp(prefix='metrics_tmp_', suffix='.csv', dir=os.path.dirname(path))
    try:
        with os.fdopen(tmp_fd, 'w', encoding='utf-8', newline='') as tf:
            writer = csv.DictWriter(tf, fieldnames=header)
            if write_header:
                writer.writeheader()
            writer.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in row_dict.items()})
            tf.flush()
            try:
                os.fsync(tf.fileno())
            except Exception:
                pass
        # append tmp to actual file (create if missing)
        # If write_header and target exists, we need to skip header line from tmp
        if not os.path.exists(path):
            # move tmp to path
            os.replace(tmp_path, path)
        else:
            # append without header
            with open(tmp_path, 'r', encoding='utf-8', newline='') as tf, open(path, 'a', encoding='utf-8', newline='') as f:
                lines = tf.readlines()
                if write_header and lines:
                    lines = lines[1:]
                for ln in lines:
                    f.write(ln)
                try:
                    f.flush()
                    os.fsync(f.fileno())
                except Exception:
                    pass
            try:
                os.unlink(tmp_path)
            except Exception:
                pass
    except Exception:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
        raise
