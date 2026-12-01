from biciradar.gbfs import available

def test_regular_count():
    assert available({"num_bikes_available": 3}) == 3

def test_typed_count():
    assert available({"vehicle_types_available": [{"count": 2}, {"count": 1}]}) == 3
