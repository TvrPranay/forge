"""Links for notification emails. The app that owns a link registers how to build it."""
_builders = {}


def link_for(action):
    """Decorator: `build(user) -> url`, called at the moment an email is sent."""
    def register(build):
        _builders[action] = build
        return build
    return register


def build_link(user, action):
    return _builders[action](user) if action else ""
