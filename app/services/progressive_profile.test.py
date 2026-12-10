from typing import Tuple

from progressive_profile import ProgressiveProfile
from progressive_profile import profile

def test_progressive_profile():
    profile1 = ProgressiveProfile()
    profile1.begin('test')
    profile1.end()

    profile2 = ProgressiveProfile()
    profile2.begin('test2')
    profile2.end()

    profile3 = ProgressiveProfile()
    profile3.begin('test3')
    profile3.end()

    def test_progressive_profile_empty():
        profile4 = ProgressiveProfile()
        profile4.begin('test4')
        profile4.end()
        assert profile4.get_stats() == {}

    def test_progressive_profile_single():
        profile5 = ProgressiveProfile()
        profile5.begin('test5')
        profile5.begin('test5')
        profile5.end()
        assert profile5.get_stats() == {'test5': 2}

    def test_progressive_profile_multiple():
        profile6 = ProgressiveProfile()
        profile6.begin('test6')
        profile6.begin('test6')
        profile6.begin('test6')
        profile6.end()
        assert profile6.get_stats() == {'test6': 3}
