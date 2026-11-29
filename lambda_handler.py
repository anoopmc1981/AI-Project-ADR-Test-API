"""
AWS Lambda handler for Test API
Wraps Flask app for API Gateway
"""

import json
import os
import sys
from io import BytesIO

# Add app directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app

def lambda_handler(event, context):
    """
    AWS Lambda handler for API Gateway events
    
    Args:
        event: API Gateway event
        context: Lambda context
    
    Returns:
        API Gateway formatted response
    """
    
    # Set Flask environment
    os.environ['FLASK_ENV'] = 'production'
    
    # Determine HTTP method
    http_method = event.get('httpMethod', 'GET')
    path = event.get('path', '/')
    
    # Build query string from parameters
    query_params = event.get('queryStringParameters') or {}
    query_string = '&'.join([f"{k}={v}" for k, v in query_params.items() if v])
    
    # Build full path with query string
    if query_string:
        path = f"{path}?{query_string}"
    
    # Get request body
    body = event.get('body', '')
    
    # Create Flask test client
    with app.test_client() as client:
        # Make request to Flask app
        if http_method == 'GET':
            response = client.get(path)
        elif http_method == 'POST':
            response = client.post(
                path,
                data=body,
                content_type='application/json'
            )
        elif http_method == 'OPTIONS':
            response = client.options(path)
        else:
            response = client.open(path, method=http_method)
        
        # Format response for API Gateway
        return {
            'statusCode': response.status_code,
            'body': response.get_data(as_text=True),
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type,Authorization',
                'Access-Control-Allow-Methods': 'GET,POST,OPTIONS'
            }
        }
