from flask import Flask
from flask_restful import Api
from werkzeug.contrib.fixers import ProxyFix
from xonfig import get_option

app = None


def __flask_setup():
    global app

    app = Flask(__name__)
    app.wsgi_app = ProxyFix(app.wsgi_app)

    app.config['DEVELOPMENT'] = get_option('FLASK', 'DEVELOPMENT')
    app.config['DEBUG'] = get_option('FLASK', 'DEBUG')


def __api_setup():
    global app

    from esearch_api.endpoints import Search, SearchPaged, SearchFollower, SearchFollowing, SearchPath, Stats
    api = Api(app)
    api.add_resource(Search, '/search')
    api.add_resource(SearchPaged, '/search-paged')
    api.add_resource(SearchFollower, '/search-follower/<following>')
    api.add_resource(SearchFollowing, '/search-following/<follower>')
    api.add_resource(SearchPath, '/search-path')
    api.add_resource(Stats, '/stats')


def __run_dev_server():
    global app

    app.run(host='127.0.0.1', port=8089)


__flask_setup()
__api_setup()


def main():
    __run_dev_server()


if __name__ == '__main__':
    main()
