from guest_auth import GuestAuth
from flask import Flask, request, jsonify

app = Flask(__name__)
guest_auth = GuestAuth(app)

@app.route('/guest', methods=['GET'])
def guest_endpoint():
    token = guest_auth.get_token()
    # Use token to authenticate guest requests
    return jsonify({'status': 'ok', 'data': {'username': 'example_user'}})

@app.route('/guest/data', methods=['GET'])
def guest_data_endpoint():
    # Use token to authenticate guest requests and get user data
    token = guest_auth.get_token()
    user_data = guest_auth.get_user_data(token)
    return jsonify(user_data)

if __name__ == '__main__':
    app.run(debug=True)
