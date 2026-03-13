import numpy as np
import soundfile as sf
import pytest


@pytest.fixture(scope="session")
def test_audio_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("audio")


@pytest.fixture(scope="session")
def stereo_wav(test_audio_dir):
    """正常なステレオWAV"""
    path = test_audio_dir / "stereo.wav"
    sr = 44100
    t = np.linspace(0, 3.0, sr * 3, endpoint=False)
    left = 0.5 * np.sin(2 * np.pi * 440 * t)
    right = 0.4 * np.sin(2 * np.pi * 440 * t)
    sf.write(path, np.column_stack([left, right]), sr)
    return path


@pytest.fixture(scope="session")
def mono_wav(test_audio_dir):
    """モノラルWAV"""
    path = test_audio_dir / "mono.wav"
    sr = 44100
    t = np.linspace(0, 3.0, sr * 3, endpoint=False)
    sf.write(path, 0.5 * np.sin(2 * np.pi * 440 * t), sr)
    return path


@pytest.fixture(scope="session")
def silence_wav(test_audio_dir):
    """無音WAV"""
    path = test_audio_dir / "silence.wav"
    sf.write(path, np.zeros((44100 * 2, 2)), 44100)
    return path


@pytest.fixture(scope="session")
def short_wav(test_audio_dir):
    """極短WAV (100ms)"""
    path = test_audio_dir / "short.wav"
    sr = 44100
    n = int(sr * 0.1)
    t = np.linspace(0, 0.1, n, endpoint=False)
    mono = 0.5 * np.sin(2 * np.pi * 440 * t)
    sf.write(path, np.column_stack([mono, mono]), sr)
    return path


@pytest.fixture
def non_audio_file(tmp_path):
    """音声ではないファイル"""
    path = tmp_path / "fake.txt"
    path.write_text("this is not audio")
    return path


@pytest.fixture
def db(tmp_path):
    """テスト用SQLiteインスタンス"""
    from db.database import Database
    return Database(tmp_path / "test.db")


@pytest.fixture
def client(db, mocker, tmp_path):
    from fastapi.testclient import TestClient
    from main import create_app
    from deps import get_db
    mocker.patch("config.UPLOAD_DIR", tmp_path / "uploads")
    (tmp_path / "uploads").mkdir()
    mocker.patch("services.fingerprint.identify_track", return_value={"status": "no_match"})
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)
