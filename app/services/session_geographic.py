from flask import jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_restful import Resource
from geolite2 import geolite2


class SessionGeographic(Resource):
    @jwt_required()
    def get(self):
        user_id = get_jwt_identity()
        ip_address = request.remote_addr
        reader = geolite2.reader()
        location_info = reader.get(ip_address)
        if location_info:
            country = location_info.get('country', {}).get('iso_code')
            region = location_info.get('subdivisions', [{}])[0].get('iso_code')
            geolite2.close()
            # Add your logic to restrict logins by country/region here
            # For example:
            # if country not in allowed_countries:
            #     return jsonify({"message": "Access denied from this country"}), 403
            return jsonify({"message": f"User {user_id} logged in from {country}/{region}"}), 200
        else:
            geolite2.close()
            return jsonify({"message": "Unable to determine location"}), 400
