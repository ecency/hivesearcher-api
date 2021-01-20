from flask import Flask
from flask_restful import Api
from werkzeug.contrib.fixers import ProxyFix
from flask_cors import CORS

app = None


def __flask_setup():
    global app

    app = Flask(__name__)
    app.wsgi_app = ProxyFix(app.wsgi_app)


def __api_setup():
    global app

    from esearch_api.endpoints import Search, SearchPaged, SearchAccount, SearchTag, SearchFollower, \
        SearchFollowing, SearchPath, Stats, State, GenKey

    api = Api(app)
    api.add_resource(Search, '/search')
    api.add_resource(SearchPaged, '/search-paged')
    api.add_resource(SearchAccount, '/search-account')
    api.add_resource(SearchTag, '/search-tag')
    api.add_resource(SearchFollower, '/search-follower/<following>')
    api.add_resource(SearchFollowing, '/search-following/<follower>')
    api.add_resource(SearchPath, '/search-path')
    api.add_resource(Stats, '/stats')
    api.add_resource(State, '/state')
    api.add_resource(GenKey, '/gen_key')

    CORS(app, resources={
        '/packages': {'origins': 'https://search.esteem.app'},
        '/gen_key': {'origins': 'https://search.esteem.app'}
    })


def __run_dev_server():
    global app

    app.config['DEVELOPMENT'] = True
    app.config['DEBUG'] = True

    app.run(host='127.0.0.1', port=8089)


__flask_setup()
__api_setup()


def main():
    __run_dev_server()


if __name__ == '__main__':
    main()
