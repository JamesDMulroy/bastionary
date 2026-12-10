Usage: bastion [options]

Options:
  -b, --brokers <brokers>      List of Kafka brokers (e.g., 'localhost:9092')
  -m, --message <message>         Message to produce to Kafka topic
  -c, --config <config_file>     Path to configuration file
  -s, --schema <schema>          Kafka schema for the message
  -i, --id                     Produce message to Kafka topic
  -m, --max_retries           Maximum number of retries
  -t, --timeout               Timeout in seconds for retries
  -h, --help               Show this help message
  -v, --version             Show version number
  --log-level             Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
