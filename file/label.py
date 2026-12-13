def tag(words, values):
    tags = ["O"] * len(words)
    for field, value in values.items():
        parts = value.split()
        n = len(parts)
        if not n:
            continue
        for i in range(len(words) - n + 1):
            if words[i:i + n] == parts:
                tags[i:i + n] = [f"B-{field}"] + [f"I-{field}"] * (n - 1)
    return tags