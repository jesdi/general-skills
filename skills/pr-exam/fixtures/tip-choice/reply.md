The draft is empty, so start with the check that turns a write away, and then ask yourself how the stored token can stop matching what an older holder has.

`lease.py`
```python
    def write(self, name, token, key, value):
        held = self.backend.get(name)
        if not held or held["token"] != token:
            raise LeaseLost(name)
        self.backend.put(key, value)
```
