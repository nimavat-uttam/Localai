def pdf(text="The launch code name is Falcon"):
    stream = f"BT /F1 12 Tf 20 100 Td ({text}) Tj ET"
    objects = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>",
               "<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 200]/Contents 4 0 R"
               "/Resources<</Font<</F1 5 0 R>>>>>>",
               f"<</Length {len(stream)}>>stream\n{stream}\nendstream",
               "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    out, offsets = "%PDF-1.4\n", []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj{body}endobj\n"
    xref = len(out)
    out += "xref\n0 6\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
    return (out + f"trailer<</Size 6/Root 1 0 R>>\nstartxref\n{xref}\n%%EOF").encode()


def test_auth(client, login):
    headers = login()
    assert client.get("/users/me", headers=headers).json()["email"] == "a@example.com"
    assert client.get("/users/me").status_code == 401
    assert client.get("/users/me", headers={"Authorization": "Bearer bad"}).status_code == 401
    dup = {"email": "a@example.com", "full_name": "A", "password": "password123"}
    assert client.post("/auth/register", json=dup).status_code == 409


def test_crud_isolation_and_relationships(client, login):
    a, b = login(), login("b@example.com")
    cat = client.post("/categories", json={"name": "Work"}, headers=a).json()["id"]
    task = client.post("/tasks", json={"title": "Report", "category_id": cat}, headers=a).json()["id"]
    url = f"/tasks/{task}"
    assert client.get(url, headers=b).status_code == 404
    assert client.post("/tasks", json={"title": "x", "category_id": cat}, headers=b).status_code == 404
    assert client.patch(url, json={"completed": True}, headers=a).json()["completed"]
    assert client.get("/tasks?q=rep&completed=true", headers=a).json()["total"] == 1
    assert client.put(url, json={"title": "New", "category_id": cat}, headers=a).json()["completed"] is False
    assert client.patch(url, json={"title": None}, headers=a).status_code == 422
    assert client.delete(f"/categories/{cat}", headers=a).status_code == 204
    assert client.get(url, headers=a).json()["category_id"] is None
    assert client.delete(url, headers=a).status_code == 204


def test_ai_and_history(client, login, mock_ai):
    a = login()
    first = client.post("/ai/ask", json={"question": "Hi"}, headers=a).json()
    cid = first["conversation_id"]
    client.post("/ai/ask", json={"question": "More", "conversation_id": cid}, headers=a)
    assert client.get(f"/messages?conversation_id={cid}", headers=a).json()["total"] == 4
    client.delete(f"/conversations/{cid}", headers=a)
    assert client.get("/messages", headers=a).json()["total"] == 0


def test_ollama_unavailable(client, login):
    a = login()
    assert client.post("/ai/ask", json={"question": "Hi"}, headers=a).status_code == 503
    assert client.get("/conversations", headers=a).json()["total"] == 0
    assert client.get("/health").json()["status"] == "degraded"
    assert client.post("/documents", files={"file": ("a.pdf", pdf())}, headers=a).status_code == 503
    assert client.get("/documents", headers=a).json() == []


def test_documents(client, login, mock_ai):
    a, b = login(), login("b@example.com")
    assert client.post("/documents", files={"file": ("a.pdf", b"nope")}, headers=a).status_code == 415
    doc = client.post("/documents", files={"file": ("a.pdf", pdf())}, headers=a).json()["id"]
    r = client.post(f"/documents/{doc}/ask", json={"question": "Code name?"}, headers=a).json()
    assert r["sources"][0]["page"] == 1 and "Falcon" in r["sources"][0]["excerpt"]
    assert len(client.get(f"/documents/{doc}/history", headers=a).json()) == 2
    assert client.post(f"/documents/{doc}/ask", json={"question": "?"}, headers=b).status_code == 404
    assert client.get("/dashboard", headers=a).json()["documents"] == 1
    assert client.delete(f"/documents/{doc}", headers=a).status_code == 204
    assert client.get("/dashboard", headers=a).json()["conversations"] == 0
