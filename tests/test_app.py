"""Tests for the plagiarism-api endpoints, run against an in-memory MongoDB (mongomock).

spaCy is replaced by a small fake model, so the tests run quickly without downloading the language model.
"""
import importlib
import os
import sys
import types

import mongomock
import pymongo
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "web"))


class FakeDoc:
    def __init__(self, text):
        self.words = set(text.lower().split())

    def similarity(self, other):
        union = self.words | other.words
        return len(self.words & other.words) / len(union) if union else 0.0


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(pymongo, "MongoClient", mongomock.MongoClient)
    monkeypatch.setitem(sys.modules, "spacy", types.SimpleNamespace(load=lambda name: FakeDoc))
    monkeypatch.setenv("ADMIN_PASSWORD", "test-admin")
    import app as app_module
    app_module = importlib.reload(app_module)
    return app_module.app.test_client()


def post(client, path, body):
    return client.post(path, json=body).get_json()


def register(client, username="kathia", password="123xyz"):
    return post(client, "/register", {"username": username, "password": password})


def detect(client, password="123xyz", text1="the cat sat", text2="the cat sat"):
    return post(client, "/detect", {"username": "kathia", "password": password, "text1": text1, "text2": text2})


def test_detect_returns_similarity(client):
    register(client)
    res = detect(client)
    assert res["status"] == 200
    assert res["similarity"] == 1.0


def test_duplicate_username_is_rejected(client):
    register(client)
    assert register(client)["status"] == 301


def test_wrong_password_is_blocked_and_costs_no_token(client):
    register(client)
    res = detect(client, password="wrong")
    assert res["status"] == 302
    assert "similarity" not in res
    for _ in range(6):
        assert detect(client)["status"] == 200
    assert detect(client)["status"] == 303


def test_unknown_user(client):
    assert detect(client)["status"] == 301


def test_refill_requires_the_admin_password(client):
    register(client)
    assert post(client, "/refill", {"username": "kathia", "admin_pw": "abc123", "refill": 5})["status"] == 304
    assert post(client, "/refill", {"username": "kathia", "admin_pw": "test-admin", "refill": -1})["status"] == 307
    assert post(client, "/refill", {"username": "kathia", "admin_pw": "test-admin", "refill": 0})["status"] == 200
    assert detect(client)["status"] == 303
    assert post(client, "/refill", {"username": "kathia", "admin_pw": "test-admin", "refill": 2})["status"] == 200
    assert detect(client)["status"] == 200


def test_refill_disabled_without_admin_password(client, monkeypatch):
    import app as app_module
    monkeypatch.setattr(app_module, "ADMIN_PASSWORD", "")
    register(client)
    assert post(client, "/refill", {"username": "kathia", "admin_pw": "", "refill": 5})["status"] in (305, 306)
    assert post(client, "/refill", {"username": "kathia", "admin_pw": "anything", "refill": 5})["status"] == 306


def test_missing_fields(client):
    assert post(client, "/detect", {"username": "kathia"})["status"] == 305
