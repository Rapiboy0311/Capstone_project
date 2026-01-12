import requests
import json

def create_ngrok_endpoint(api_key):
    url = "https://api.ngrok.com/endpoints"

    # Endpoint data
    endpoint_data = {
        "bindings": ["public"],
        "description": "sample cloud endpoint",
        "url": "https://endpoint-example2.com",  # Replace with your desired URL
        "metadata": "{\"environment\": \"staging\"}",
        "traffic_policy": "{\"on_http_request\":[{\"actions\":[{\"type\":\"deny\",\"config\":{\"status_code\":404}}]}]}",
        "type": "cloud"
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Ngrok-Version": "2"  # Ensure you specify the API version
    }

    try:
        # Send POST request to create the endpoint
        response = requests.post(url, headers=headers, data=json.dumps(endpoint_data))

        # Check response status
        if response.status_code == 201:
            print("Endpoint created successfully:")
            print(response.json())
        else:
            print(f"Failed to create endpoint: {response.status_code}")
            print(response.text)

    except Exception as e:
        print(f"An error occurred: {e}")

# Your Ngrok API key
ngrok_api_key = '2nv105emjkz3gbN38t6fs9vLJ6l_H4G4Ep7PQQqpRJzC8iAt'
create_ngrok_endpoint(ngrok_api_key)
