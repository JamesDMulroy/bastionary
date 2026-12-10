from test_helper import run_with_database

def test_domain_verification_txt_challenge():
    # Given: domain name
    domain = 'example.com'
    # When: TXT challenge is present
    with run_with_database() as db:
        db.create_domain(domain)
        db.create_txt_challenge(domain)
        assert db.verify_txt_challenge(domain)

def test_domain_verification_txt_challenge_absent():
    # Given: domain name
    domain = 'example.com'
    # When: no TXT challenge is present
    with run_with_database() as db:
        db.create_domain(domain)
        assert not db.verify_txt_challenge(domain)
