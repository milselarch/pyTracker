from flask import Flask
from flask_jwt import JWT, jwt_required, current_identity
from werkzeug.security import safe_str_cmp

from ServerDatabase import ServerDatabase
from ServerDatabase import User

import re

database = ServerDatabase()


def authenticate(username, password):
    if len(re.findall('^[^-]+-[^-]+$', username)) == 0:
        return

    username, origin = username.split('-')
    user = database.login(username, origin, password)
    print("AUTHENTICATE", user)
    return user


def identity(payload):
    user_id = payload['identity']
    user = database.findByID(user_id)
    print("IDENTIY", user)
    return user


app = Flask(__name__)
app.debug = True
app.config['SECRET_KEY'] = 'super-secret'

jwt = JWT(app, authenticate, identity)

@app.route('/protected')
@jwt_required()
def protected():
    return '%s' % current_identity


if __name__ == '__main__':
    app.run()