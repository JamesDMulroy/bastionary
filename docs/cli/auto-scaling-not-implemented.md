import argparse

def train_model(args):
    # Train model here
    pass

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--name', type=int, help='Number of epochs to train')
    parser.add_argument('--end', type=int, help='Output frequency for model checkpoints')
    parser.add_argument('--max_lr', type=float, help='Maximum learning rate')
    args = parser.parse_args()
    train_model(args)
