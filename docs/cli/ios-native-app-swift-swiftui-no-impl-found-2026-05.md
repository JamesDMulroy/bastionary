# Quick example

To use Bastionary, simply run the following Python script from the command line:

`python app/services/push_notifications.py --app-name "My App" --app-bundle-id "1234567890" --api-key "my_api_key" --api-secret "my_api_secret" --region "us-east-1"`

This will send a push notification to the specified app bundle id.

# Args

* `--app-name` : The name of the app to send the push notification to.
* `--app-bundle-id` : The bundle id of the app to send the push notification to.
* `--api-key` : The API key of the app to send the push notification to.
* `--api-secret` : The API secret of the app to send the push notification to.
* `--region` : The region to send the push notification to.

# Sample output

The script will output the following to the console:

`Push notification sent to My App (1234567890) in us-east-1 region`

If the push notification is sent successfully, the script will output:

`Push notification sent successfully to My App (1234567890) in us-east-1 region`

If the push notification fails to be sent, the script will output:

`Push notification failed to be sent to My App (1234567890) in us-east-1 region`

# Caveats

Make sure to replace the placeholders (`My App`, `1234567890`, `my_api_key`, `my_api_secret`, `us-east-1`) with your actual values. Also, make sure that you have the required permissions and APIs set up in your Apple Developer account.
