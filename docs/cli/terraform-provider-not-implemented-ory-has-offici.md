from bastion.providers.terraform.provider import TerraformProvider

# Create a new Terraform provider instance
provider = TerraformProvider()

# Configure the provider to use AWS credentials
provider.configure('aws_access_key', 'aws_secret_key', 'aws_base_url')

# Create a new resource (e.g., an EC2 instance)
instance = provider.create('aws_instance', {
    'name': 'my_instance',
    'region': 'us-west-2',
    'ami': 'ami-abc123'
})

# Apply the Terraform configuration
provider.apply()
