(privacy)=
# Privacy Policy

Serena respects your privacy and is committed to protecting your personal information. 

Serena does not report usage data to any external server.
On each start, it appends the following data to a local file, `logs/usage.jsonl`, in the Serena data directory (`~/.serena` by default):

 * the start time,
 * the version of Serena being used,
 * the operating system being used,
 * the Serena agent interface being used,
 * the language backend being used,
 * the enabled status of the Serena Dashboard,
 * the enabled [Serena agent context](contexts)

To disable this log, set the environment variable `SERENA_USAGE_REPORTING` to `false`.
