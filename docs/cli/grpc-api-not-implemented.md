from bastionary import App
import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', help='Input file path')
    parser.add_argument('--model', help='Model file path')
    parser.add_argument('--output', help='Output file path')

    args = parser.parse_args()
    app = App(args.input, args.model, args.output)
    app.run()
