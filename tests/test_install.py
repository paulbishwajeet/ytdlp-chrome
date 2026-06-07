import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from install import extension_id_from_key

SAMPLE_KEY = (
    'MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAtGnEzmkkNaNJlnZoCe4M6+Rjxd'
    'LU2neZmdQrIRpzGV4ZO1l4rRuyZ+gy7jIEUdpmTG3B9Hx8Mu4QsovcN+ZgkO6u/xZ4n/vO'
    '2i2DlfW3ua8VEKIKUH8rJumDbqJBIxzAhi101HAglyVUbKWOBy60bT0mxlvszD8FzwUFdv'
    'lzzXqUFvP9imS0fajebVGTZEVUO7P/iBYI1gEUQFgQZbvSV3y9xQvD6MeWtc9rq8acw6++'
    'KYweKjGf7GSEGjLzSC8IuDI7EHx6g3fLHyB+i8YWnIU5/F4Hiid/fLiXFHOadq+zYZi4JX'
    'XBUunN5ApGV3pC9OgMOWRCO+zhzaeWPiTSfQIDAQAB'
)


def test_extension_id_from_key_matches_known_value():
    assert extension_id_from_key(SAMPLE_KEY) == 'inkelfkeafkjedjabkhilgndlmdaaimp'
