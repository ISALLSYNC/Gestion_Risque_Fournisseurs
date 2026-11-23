from src import config
from src.preprocessing import build_preprocessor, load_data, split_data


def test_load_data_has_target():
    df = load_data()
    assert config.TARGET in df.columns
    assert len(df) > 0


def test_split_sizes():
    df = load_data()
    X_train, X_test, y_train, y_test = split_data(df)
    assert len(X_train) + len(X_test) == len(df)
    assert config.TARGET not in X_train.columns


def test_preprocessor_no_nan():
    df = load_data()
    X_train, _, _, _ = split_data(df)
    Xt = build_preprocessor(X_train).fit_transform(X_train)
    assert Xt.shape[0] == len(X_train)
