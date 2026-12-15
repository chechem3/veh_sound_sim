"""`python -m vehsound_host` 入口：转调 main.main()。"""
import sys

from .main import main

if __name__ == "__main__":
    sys.exit(main())
