import argparse
import os
import sys

assert sys.version_info[0] == 3 and sys.version_info[1] >= 5, "Python 3.5 or newer required!"

os.sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))


def main():
    parser = argparse.ArgumentParser(description='')
    cmd_list = (
        'api',
        'test'
    )

    parser.add_argument('cmd', choices=cmd_list, nargs='?', default='app')

    args = parser.parse_args()
    cmd = args.cmd

    if cmd == 'api':
        from esearch_api.api import main
        main()

    if cmd == 'test':
        from esearch_api.tests import do_tests
        do_tests()


if __name__ == '__main__':
    main()
