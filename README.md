# eSearch-api

# Installing

Clone repo `git clone https://github.com/esteemapp/esearch-api && cd esearch-api`

Create virtualenv on root path of project. `virtualenv -p python3 venv` And activate it `source venv/bin/activate`

Install python requirements from requirements.txt `pip install -r requirements.txt`

Make a copy from config.ini.example as config.ini `cp config.ini.example config.ini` and configure its content

Make a copy from tokens.json.example as tokens.json `cp tokens.json.example tokens.json` and add auth tokens

#### Running 

Run `python run.py api` to start development server. 

There is gunicorn init file for production env under script/api-run.


### Testing

Run `python run.py test` to start testing.