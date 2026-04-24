from src.lib.sexpr import load, find_all


def test_find_layers(sample_board_path):
    tree = load(sample_board_path)
    layers = find_all(tree, "layers")
    assert len(layers) > 0
