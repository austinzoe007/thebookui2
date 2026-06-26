"""a_interfaces — the bottom layer: shared dataclasses + Protocol ports (seams).

Nothing here may import from any other src layer. Higher layers depend on these
Protocols, never on concrete impls, so local↔cloud is a config swap.
"""
