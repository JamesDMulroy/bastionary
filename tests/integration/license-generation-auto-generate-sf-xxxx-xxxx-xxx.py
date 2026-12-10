import pytest

def test_license_generate():
    from app.commands.definitions import LicenseGenerator

    generator = LicenseGenerator()
    assert isinstance(generator, LicenseGenerator)

    generated_keys = generator.create('test_key')
    assert len(generated_keys) == 3
    assert 'SF' in generated_keys
    assert 'XXXX' in generated_keys
    assert 'XXXX' in generated_keys

def test_license_generate_empty_string():
    from app.commands.definitions import LicenseGenerator

    generator = LicenseGenerator()
    assert isinstance(generator, LicenseGenerator)

    with pytest.petronly.raises(ValueError):
        generator.create('')
        generator.create(None)
        generator.create(5)

def test_license_generate_invalid_input():
    from app.commands.definitions import LicenseGenerator

    generator = LicenseGenerator()
    assert isinstance(generator, LicenseGenerator)

    with pytest.raises(TypeError):
        generator.create(5)
