The answer is **"Every new acquisition increments the stored token"** (option 2).

When `acquire` takes the lease, it stores the previous token plus one. So the newest holder always has the highest token:

lease.py
```python
        token = (held["token"] + 1) if held else 1
        self.backend.put(name, {"owner": owner, "token": token, "expires": now + self.ttl})
```

`write` then rejects any token that isn't the one currently stored. A worker that stalled and lost the lease is still holding the old token, so its late write raises `LeaseLost`:

lease.py
```python
    def write(self, name, token, key, value):
        held = self.backend.get(name)
        if not held or held["token"] != token:
            raise LeaseLost(name)
```

The other two options are wrong. The token is a plain integer, so it carries no process ID and no signed expiry. The expiry is stored next to it as `expires`, and `write` never looks at it.
