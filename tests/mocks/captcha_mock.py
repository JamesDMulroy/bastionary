"""
import json

def _random_string(length):
    import random
    import string
    letters = string.ascii_letters
    digits = string.digits
    chars = letters + digits
    return ''.join(random.choice(chars) for _ in range(length))

class Captcha:
    def __init__(self):
        self.image_path = 'image.jpg'
        self.code = _random_string(6)

class TextCaptcha(Captcha):
    def __init__(self):
        self.text = _random_string(10)

class ImageCaptcha(Captcha):
    def __init__(self):
        self.image_path = 'image.jpg'
        self.code = _random_string(6)

def text_captcha():
    return TextCaptcha()

def image_captcha():
    return ImageCaptcha()

def captcha_factory(type):
    if type == 'text':
        return text_captcha()
    elif type == 'image':
        return image_captcha()
    else:
        raise ValueError('Invalid captcha type')

def captcha():
    return captcha_factory('text')

def captcha_image():
    return captcha_factory('image')

def captcha_dict_factory():
    return {
        'text': captcha(),
        'image': captcha_image()
    }

def json_captcha_dict_factory():
    return json.dumps(captcha_dict_factory())

# Example usage
# print(captcha())
# print(captcha_image())
# print(captcha_dict_factory())
# print(json_captcha_dict_factory()) = json.loads(json_captcha_dict_factory())
# print(compared_dict['text'].code)
# print(compared_dict['image'].image_path)
"""
