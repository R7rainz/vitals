# Security

Please do not open an issue for a security problem. [Report it privately](https://github.com/R7rainz/vitals/security/advisories/new)
instead. Only the maintainers can read that. Say what an attacker needs, what they get, and how to see it.

Only the newest version gets fixes.

**What counts:** anything that lets somebody without the key in `~/.vitals/key` talk to Vitals, that shows a login or an API key,
that lets an agent say yes in the person's name, or that runs a command nobody asked for because of a name, a file or a web page.

**What is known and meant to be so:** an agent works with your rights in your folders. Vitals is not a sandbox. See
[Safety](README.md#safety).
