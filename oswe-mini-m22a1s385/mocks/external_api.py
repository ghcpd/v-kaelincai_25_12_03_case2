"""
A tiny Flask app to mock an external calendar or provider API.
Supports immediate success, delayed response, and intermittent errors to test retries.
"""
from flask import Flask, request, jsonify
import time

app = Flask(__name__)

@app.route('/v1/book', methods=['POST'])
def book():
    data = request.json or {}
    mode = data.get('mode', 'ok')
    if mode == 'delayed':
        time.sleep(2)
        return jsonify({'status':'ok','msg':'delayed'}), 200
    if mode == 'error':
        return jsonify({'status':'error','msg':'provider failed'}), 500
    return jsonify({'status':'ok','msg':'booked','provider_id':'prov-' + str(int(time.time()))}), 200

if __name__ == '__main__':
    app.run(port=5003)
