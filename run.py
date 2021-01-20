import argparse
import os
import sys

assert sys.version_info[0] == 3 and sys.version_info[1] >= 5, "Python 3.5 or newer required!"

os.sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

from esearch_api.util import assert_env_vars

assert_env_vars('DB_URI')


def main():
    parser = argparse.ArgumentParser(description='')
    cmd_list = (
        'api',
        'account_cache',
        'tag_cache',
        'create_db',
        'create_data',
        'drop_db',
        'test'
    )

    parser.add_argument('cmd', choices=cmd_list, nargs='?', default='app')

    args = parser.parse_args()
    cmd = args.cmd

    if cmd == 'api':
        from esearch_api.app import main
        main()

    if cmd == 'account_cache':
        from esearch_api.account_cache import main
        main()

    if cmd == 'tag_cache':
        from esearch_api.tag_cache import main
        main()

    if cmd == 'create_db':
        from esearch_api.db_tool import create_db
        create_db()

    if cmd == 'create_data':
        from esearch_api.db_tool import create_data
        create_data()

    if cmd == 'drop_db':
        from esearch_api.db_tool import drop_db
        drop_db()

    if cmd == 'test':
        from esearch_api.tests import do_tests
        do_tests()


if __name__ == '__main__':
    main()
