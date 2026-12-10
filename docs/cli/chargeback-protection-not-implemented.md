**Chargeback Protection CLI Example**
=====================================

**Quick Example**
---------------

`python cli.py --chargeback --amount 100 --period 30`
`python cli.py --chargeback --amount 100 --period 30 --rate 0.1`

**Args**
-------

| Argument     | Description                | Required |
| ---        | ---                      | ---    |
| `--amount`  | Amount to protect         | Yes    |
| `--period`   | Time period in days       | Yes    |
| `--rate`    | Interest rate (decimal)    | No     |

**Sample Output**
---------------

`Chargeback protection applied for $100 for 30 days at 0.1% interest rate`

**Caveats**
------------

* Chargeback protection is not implemented yet.
* This example is just a placeholder.
* You should replace `cli.py` with the actual script name.
* The interest rate should be a decimal value between 0 and 1.
* The amount and time period should be integers.
