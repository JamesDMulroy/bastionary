from profile_pictures import load_pictures

pictures = load_pictures(["path/to/picture1.jpg", "path/to/picture2.jpg"])

# Get picture metadata
for picture in pictures:
    print(picture.filename)
    print(picture.width, picture.height)
    print(picture.mode)

# Display pictures
for picture in pictures:
    picture.show()
