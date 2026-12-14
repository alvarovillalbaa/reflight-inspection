"""Run the unchanged integer-corrected CLI with the complete record API."""
import runpy
import record
if __name__ == '__main__':
    runpy.run_path(str(record.ADAPTER/'study.py'), run_name='__main__')
