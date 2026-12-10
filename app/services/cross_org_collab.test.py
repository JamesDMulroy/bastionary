from cross_org_collab import cross_org

def test_cross_org_collab_happy_path():
    collab = cross_org.Collaboration()
    assert collab.get_result() == 'success'

def test_cross_org_collab_empty_list():
    collab = cross_org.Collaboration([])
    assert collab.get_result() == 'error: empty list'

def test_cross_org_collab_non_string_list():
    collab = cross_org.Collaboration(['a', 1, 3])
    assert collab.get_result() == 'error: non-string in list'
