import bastion
import numpy as np
import torch

# Create a more complex instance with multiple pages
app = bastion.App("My Website", "https://example.com")
pages = ["home", "about", "contact"]

# Define a page handler for each page
def home_page():
    return bastion.Page(
        title="Home Page",
        body="Welcome to my website!"
    )

def about_page():
    return bastion.Page(
        title="About Me",
        body=f"You can use numpy for numerical computations: {np.array([1, 2, 3])}"
    )

def contact_page():
    return bastion.Page(
        title="Contact",
        body=f"You can use torch for machine learning: {torch.randn(10, 10)}"
    )

# Add pages to the app
for page_name in pages:
    if page_name == "home":
        app.add_page(home_page())
    elif page_name == "about":
        app.add_page(about_page())
    elif page_name == "contact":
        app.add_page(contact_page())

# Render the app
app.render()
