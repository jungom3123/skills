# Example source snapshot.
def greet(name):
    if not name.strip():
        raise ValueError("name required")
    return f"Hello, {name.strip()}"
