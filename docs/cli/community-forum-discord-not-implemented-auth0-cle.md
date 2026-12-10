import argparse
import os
import sys
import base64
import json
import requests
import time

parser = argparse.ArgumentParser()
parser.add_argument('--username', help='Username for authentication')
parser.add_argument('--password', help='Password for authentication')
parser.add_argument('--host', help='API host to query')
parser.add_argument('--db', help='Database name to query')
args = parser.parse_args()
