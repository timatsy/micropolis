"""Keep previously shared commands working after the move to cases."""
from runpy import run_module

if __name__ == "__main__":
    run_module("cases.run", run_name="__main__")
