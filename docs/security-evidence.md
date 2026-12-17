# Security evidence: password handling

## 1. Only one-way hashes are stored

```
$ sqlite3 instance/dev.db "select id, email, substr(password_hash,1,20) from users;"
1 | student@example.com | scrypt:32768:8:1$Vs6
2 | other@example.com   | scrypt:32768:8:1$c47

$ sqlite3 instance/dev.db "SELECT COUNT(*) FROM users WHERE password_hash NOT LIKE 'scrypt:%' AND password_hash NOT LIKE 'pbkdf2:%';"
0
```

Hashes are truncated here on purpose. Each starts with `scrypt:` and carries its own random salt.

## 2. Wrong-password login

```
$ curl -i -X POST http://127.0.0.1:5001/login -H "Content-Type: application/json" -d '{"email":"student@example.com","password":"wrong-password"}'
HTTP/1.1 401 UNAUTHORIZED
Content-Type: application/json

{
  "code": "invalid_credentials",
  "message": "Invalid email or password"
}
```

An unknown email returns the identical response, so the API does not reveal which emails have accounts.

## 3. How verification works

Registration stores only a salted scrypt hash. At login, `check_password_hash`
hashes the typed password with the same method and salt and compares the
result to the stored hash. The real password is never saved or recovered.
