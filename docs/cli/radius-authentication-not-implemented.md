Usage: bastion.py [options]

Options:
  -u, --username <username>   Authentication username
  -p, --password <password>    Authentication password
  -s, --server <server>         Server to connect to
  -c, --certs <certificate>     Certificate for server authentication
  -h, --help                   Show this message and exit
  -v, --version                Show version of bastion
  -V, --verbose                Enable verbose mode

Examples:
  bastion.py -u user1 -p password1 -s server1
  bastion.py -u user1 -p password1 -s server1 -c cert1.pem
