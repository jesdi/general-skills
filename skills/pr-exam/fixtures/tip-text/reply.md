Your draft is empty, so start with what `acquire` gives a worker besides the lease, and follow that value to every later method that takes it.

`lease.py`
```python
    def acquire(self, name, owner):
        now = self.clock()
        held = self.backend.get(name)
        if held and held["expires"] > now and held["owner"] != owner:
            return None
        token = (held["token"] + 1) if held else 1
        self.backend.put(name, {"owner": owner, "token": token, "expires": now + self.ttl})
        return token
```
