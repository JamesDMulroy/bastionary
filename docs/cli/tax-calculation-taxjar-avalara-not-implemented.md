from docopt import docopt

class TaxCalculator:
    def __init__(self, tax_year, tax_rate, income):
        self.tax_year = tax_year
        self.tax_rate = tax_rate
        self.income = income

    def calculate_tax(self):
        tax = self.income * self.tax_rate
        return tax

def main():
    tax_year = int(docopt.__doc__)
    tax_rate = float(docopt["tax_rate"])
    income = float(docopt["income"])
    tax_calculator = TaxCalculator(tax_year, tax_rate, income)
    tax = tax_calculator.calculate_tax()
    print("Tax:", tax)
