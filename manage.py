#!/usr/bin/env python
"""Django command-line entry point."""
import os
import sys


def main():
    # `manage.py test` uses the test settings unless told otherwise.
    default = "config.settings.test" if "test" in sys.argv[1:2] else "config.settings.dev"
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", default)
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
