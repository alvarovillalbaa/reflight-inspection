"""Unchanged independent scientific audit through the complete record API."""
import runpy
import record
scientific = record.original('audit')
verify = scientific.verify
if __name__ == '__main__':
    runpy.run_path(str(record.ADAPTER/'audit.py'), run_name='__main__')
