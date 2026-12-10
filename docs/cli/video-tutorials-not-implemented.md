usage: bastion.py [-h] [-v] [-a {0,1}] [-s {0,1}] [-c {0,1}] [-d {0,1}]
                  [-t <string>] [-o <string>] [-n <int>]

optional arguments:
  -h, --help            show this help message
  -v, --verbose         increase verbosity
  -a, --async           run asynchronously
  -s, --sync           run synchronously
  -c, --continue       continue running even if errors occur
  -d, --debug         debug mode
  -t, --title <string>  set title
  -o, --output <string>  set output file
  -n, --num <int>      set number of iterations

**Sample Output**

bastion.py -a -o output.csv -t My Title -n 10
