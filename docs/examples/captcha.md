from bastion.captcha import Captcha

# Create a complex captcha with multiple layers and colors
captcha = Captcha(
    width=200,
    height=50,
    layer_count=2,
    chars=['a', 'b', 'c', 'd', 'e', 'f', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9'],
    colors=['black', 'red', 'blue', 'yellow'],
    image_format='png'
)
image = captcha.generate()
print(image)
