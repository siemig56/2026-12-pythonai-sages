"""Utilities for parsing the contents of Linux account database files.

This module creates three temporary text files (``passwd``, ``shadow``,
and ``group``), parses their records, merges the account information,
and stores the resulting account list in the module-level ``result`` variable.

The UID filtering is based on the convention that regular users have UID
values greater than or equal to 1000.
"""

from datetime import date, timedelta

# Paths of the generated text files.
FILE_PASSWD = 'etc_passwd.txt'
FILE_SHADOW = 'etc_shadow.txt'
FILE_GROUPS = 'etc_groups.txt'

# Mapping of password-hash identifier prefixes to human-readable names.
ALGORITHMS = {
    '1': 'md5crypt',
    '2a': 'bcrypt (Blowfish)',
    '2b': 'bcrypt (Blowfish)',
    '2x': 'bcrypt (Blowfish)',
    '2y': 'bcrypt (Blowfish)',
    '3': 'NTHASH',
    '5': 'sha256crypt',
    '6': 'sha512crypt',
    '7': 'scrypt',
    'y': 'yescrypt',
    '8': 'PBKDF2',
    'gy': 'gost-yescrypt',
    'md5': 'Solaris MD5',
    'sha1': 'PBKDF1 with SHA-1',
    '': 'DES',
}


# Generate a representative /etc/passwd file.
with open(FILE_PASSWD, mode='wt', encoding='utf-8') as file:
    file.write("""# File: /etc/passwd
root:x:0:0:root:/root:/bin/bash
daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin
bin:x:2:2:bin:/bin:/usr/sbin/nologin
sys:x:3:3:sys:/dev:/usr/sbin/nologin
alice:x:1000:1000:Alice:/home/alice:/bin/bash
bob:x:1001:1001:Bob:/home/bob:/bin/bash
carol:x:1002:1002:Carol:/home/carol:/bin/bash
dave:x:1003:1003:Dave:/home/dave:/bin/bash
eve:x:1004:1004:Eve:/home/eve:/bin/bash
mallory:x:1005:1005:Mallory:/home/mallory:/bin/bash
""")


# Generate a representative /etc/shadow file.
with open(FILE_SHADOW, mode='wt', encoding='utf-8') as file:
    file.write("""# File: /etc/shadow
root:*:10957:0:99999:7:::
daemon:*:10957:0:99999:7:::
bin:*:10957:0:99999:7:::
sys:*:10957:0:99999:7:::
alice:$6$5H0QpwprRiJQR19Y$bXGOh7dIfOWpUb/Tuqr7yQVCqL3UkrJns9.7msfvMg4ZO/PsFC5Tbt32PXAw9qRFEBs1254aLimFeNM8YsYOv.:10957:0:99999:7:::
bob:$6$P9zn0KwR$tgfvvFWJJ5FKmoXiP5rXWOjwoEBOEoAuBi3EphRbJqqjWYvhEM2wa67L9XgQ7W591FxUNklkDIQsk4kijuhE50:10957:0:99999:7:::
carol:!$1$.QKDPc5E$SWlkjRWexrXYgc98F.:10957:0:99999:7:::
dave:!$6$wXtY9ZoG$MxaKfj3Z8F9G8wKz7LU0:10957:0:99999:7:::
eve:!!:10957:0:90:5:30:10988:
mallory: :::::::
""")


# Generate a representative /etc/group file.
with open(FILE_GROUPS, mode='wt', encoding='utf-8') as file:
    file.write("""# File: /etc/group
root::0:root
daemon::1:root,daemon
bin::2:root,bin,daemon
sys::3:root
sudo::4:
users::1001:alice,bob,carol,dave,eve
staff::1002:alice,bob,eve
admins::1003:eve
""")


def asstr(string, default=None):
    """Return a non-empty string or a supplied fallback value.

    Empty strings are treated as missing values.  Whitespace-only strings
    are intentionally retained because this helper performs no trimming.

    >>> asstr('alice')
    'alice'
    >>> asstr('') is None
    True
    >>> asstr('', 'unknown')
    'unknown'
    >>> asstr('   ')
    '   '

    :param string: String value to validate.
    :param default: Value returned for an empty string.
    :return: ``string`` when non-empty, otherwise ``default``.
    """
    if string != '':
        return string
    else:
        return default


def asint(string, default=None):
    """Convert a string to an integer with a fallback for invalid values.

    Conversion is attempted exactly once.  A missing or non-numeric value
    does not raise an exception and instead returns ``default``.

    >>> asint('1000')
    1000
    >>> asint('-1')
    -1
    >>> asint('invalid') is None
    True
    >>> asint('', -1)
    -1

    :param string: Value that may contain an integer.
    :param default: Value returned when conversion raises ``ValueError``.
    :return: Parsed integer or ``default``.
    """
    try:
        return int(string)
    except ValueError:
        return default


def asdate(string, since=date(1970, 1, 1), default=None):
    """Convert a Unix shadow-day offset into a date.

    Linux ``/etc/shadow`` stores the last password change and account
    expiration as days since January 1, 1970.  Invalid values return
    ``default`` instead of raising an exception.

    >>> asdate('0')
    datetime.date(1970, 1, 1)
    >>> asdate('10957')
    datetime.date(2000, 1, 1)
    >>> asdate('1', since=date(2000, 1, 1))
    datetime.date(2000, 1, 2)
    >>> asdate('invalid') is None
    True

    :param string: Integer number of days after ``since``.
    :param since: Base date, January 1, 1970 by convention.
    :param default: Value returned for an invalid offset.
    :return: Calculated date or ``default``.
    """
    try:
        return since + timedelta(days=int(string))
    except ValueError:
        return default


def aslist(string, delimiter=',', default=None):
    """Split a comma-separated field into a list.

    Empty fields use ``default``.  A caller may select another delimiter or
    provide a different fallback list.

    >>> aslist('alice,bob')
    ['alice', 'bob']
    >>> aslist('')
    []
    >>> aslist('', ',', ['nobody'])
    ['nobody']

    :param string: Delimited text field.
    :param delimiter: Separator passed to ``str.split``.
    :param default: Value returned for an empty field.
    :return: List of field elements or ``default``.
    """
    if string != '':
        return string.split(delimiter)
    elif default is not None:
        return default
    else:
        return []


def read(file, mode='rt', encoding='utf-8'):
    """Read and return the complete text content of a file.

    The file is opened and closed within the function, so callers do not need
    to manage a file handle.

    :param file: Filesystem path to read.
    :param mode: Text or binary file mode.
    :param encoding: Encoding used when ``mode`` is text mode.
    :return: Complete file content.
    """
    with open(file, mode=mode, encoding=encoding) as file:
        return file.read()


def asrecords(string, delimiter=':', comment='#'):
    """Parse delimited text into a list of field lists.

    Comment lines and whitespace-only lines are omitted.  The result is
    suitable for the passwd, shadow, and group conversion helpers below.

    >>> asrecords('# comment\\nalice:x:1000\\nbob:x:1001')
    [['alice', 'x', '1000'], ['bob', 'x', '1001']]
    >>> asrecords('; comment\\nalice|x|1000', '|', ';')
    [['alice', 'x', '1000']]

    :param string: Complete text of an account database file.
    :param delimiter: Field separator.
    :param comment: Prefix marking comment lines.
    :return: Parsed records without comments or whitespace-only lines.
    """
    return [x.split(delimiter)
            for x in string.splitlines()
            if not x.startswith(comment)
            and not x.isspace()]


def asmember(groups):
    """Create a login-to-group-name mapping from normalized groups.

    One login may belong to several groups.  The result lists each matching
    group name in the order in which the group records are processed.

    >>> groups = [{'name': 'users', 'members': ['alice', 'bob']},
    ...           {'name': 'admins', 'members': ['alice']}]
    >>> asmember(groups)
    {'alice': {'groups_names': ['users', 'admins']}, 'bob': {'groups_names': ['users']}}
    >>> asmember([])
    {}

    :param groups: Parsed group dictionaries.
    :return: Dictionary keyed by login name.
    """
    result = {}
    for group in groups:
        for member in group['members']:
            if member not in result:
                result[member] = {'groups_names': []}
            result[member]['groups_names'].append(group['name'])
    return result


def aslogins(records):
    """Extract login names from passwd-style records.

    The first field of every record is the login name.

    >>> aslogins([['root', 'x', '0'], ['alice', 'x', '1000']])
    ['root', 'alice']
    >>> aslogins([])
    []

    :param records: Parsed account records.
    :return: List of login names in record order.
    """
    return [login for login, *values in records]


def aspassword(string):
    """Interpret a password field from ``/etc/shadow``.

    Locked, disabled, and active password fields receive normalized metadata.
    The function recognizes active ``$id$salt$hash`` fields and common locked
    forms such as ``*``, ``!!``, and ``!algorithm$salt$hash``.

    >>> aspassword('$6$salt$hash')['shadow_locked']
    False
    >>> aspassword('$6$salt$hash')['shadow_algorithm']
    'sha512crypt'
    >>> aspassword('!!')['shadow_locked']
    True
    >>> aspassword('!$1$salt$hash')['shadow_algorithm']
    'md5crypt'

    :param string: Password field from a shadow record.
    :return: Dictionary containing lock, algorithm, salt, and hash metadata.
    """
    algorithm = None
    hash = None
    locked = None
    salt = None
    password = None
    match string.split('$'):
        case [' ']: locked = False
        case ['*']: locked = True
        case ['!!']: locked = True
        case ['!', algorithm, salt, hash]: locked = True
        case ['', algorithm, salt, hash]: locked = False
    return {
        'shadow_locked': locked,
        'shadow_algorithm': ALGORITHMS.get(algorithm),
        'shadow_salt': salt,
        'shadow_hash': hash,
    }


def aspasswd(records):
    """Convert passwd records into a login-keyed dictionary.

    Each resulting dictionary contains consistently named passwd fields.
    Empty strings become ``None`` and numeric fields use ``None`` when invalid.

    >>> records = [['alice', 'x', '1000', '1000', 'Alice', '/home/alice', '/bin/bash']]
    >>> result = aspasswd(records)
    >>> result['alice']['passwd_uid']
    1000
    >>> result['alice']['passwd_home']
    '/home/alice'

    :param records: Parsed colon-delimited passwd records.
    :return: Dictionary keyed by login name.
    """
    result = {}
    for login, *values in records:
         result[login] = {
            'passwd_login': asstr(login),
            'passwd_password': asstr(values[0]),
            'passwd_uid': asint(values[1]),
            'passwd_gid': asint(values[2]),
            'passwd_comment': asstr(values[3]),
            'passwd_home': asstr(values[4]),
            'passwd_shell': asstr(values[5]),
         }
    return result


def asgroups(records):
    """Convert group records into normalized group dictionaries.

    Members are split on commas, empty member lists become empty lists,
    numeric IDs are converted to integers, and empty passwords become ``None``.

    >>> asgroups([['users', '', '1001', 'alice,bob']])
    [{'name': 'users', 'password': None, 'gid': 1001, 'members': ['alice', 'bob']}]
    >>> asgroups([['sudo', '', '4', '']])[0]['members']
    []

    :param records: Parsed colon-delimited group records.
    :return: List of normalized group dictionaries.
    """
    result = []
    for name, password, gid, members in records:
        result.append({
            'name': asstr(name),
            'password': asstr(password),
            'gid': asint(gid),
            'members': aslist(members),
        })
    return result


def asshadow(records):
    """Convert shadow records into a login-keyed dictionary.

    Numeric fields and day offsets are normalized, while password metadata is
    merged from ``aspassword``.  Invalid numeric fields become ``None``.

    >>> records = [['alice', '$6$salt$hash', '10957', '0', '99999', '7', '', '', '']]
    >>> account = asshadow(records)['alice']
    >>> account['shadow_locked']
    False
    >>> account['shadow_algorithm']
    'sha512crypt'
    >>> account['shadow_last_change']
    datetime.date(2000, 1, 1)

    :param records: Parsed colon-delimited shadow records.
    :return: Dictionary keyed by login name.
    """
    result = {}
    for login, *values in records:
        result[login] = {
            'shadow_password': asstr(values[0]),
            'shadow_last_change': asdate(values[1]),
            'shadow_min_age': asint(values[2]),
            'shadow_max_age': asint(values[3]),
            'shadow_warning': asint(values[4]),
            'shadow_inactive': asint(values[5]),
            'shadow_expiration': asdate(values[6]),
            'shadow_reserved': asstr(values[7]),
        } | aspassword(values[0])
    return result


def filter_accounts(logins, passwd, shadow, groups):
    """Merge account data and select regular users.

    Regular users are defined as accounts with a passwd UID greater than or
    equal to 1000.  Missing shadow or group entries receive empty defaults.

    >>> passwd = {'root': {'passwd_uid': 0}, 'alice': {'passwd_uid': 1000}}
    >>> shadow = {'alice': {'shadow_locked': False}}
    >>> groups = {'alice': {'groups_names': ['users']}}
    >>> result = filter_accounts(['root', 'alice'], passwd, shadow, groups)
    >>> len(result)
    1
    >>> result[0]['passwd_uid']
    1000
    >>> result[0]['groups_names']
    ['users']

    :param logins: Login names in passwd record order.
    :param passwd: Login-keyed passwd dictionaries.
    :param shadow: Login-keyed shadow dictionaries.
    :param groups: Login-keyed group membership dictionaries.
    :return: Merged regular-user dictionaries.
    """
    result = []
    for login in logins:
        p = passwd.get(login, {})
        s = shadow.get(login, {})
        g = groups.get(login, {'groups_names': []})
        account = p | s | g
        if account['passwd_uid'] >= 1000:
            result.append(account)
    return result


def main():
    """Read all account files and return merged regular-user accounts.

    The function reads the generated passwd, shadow, and group files, parses
    them, merges data by login name, and filters the result by UID.

    >>> result = main()
    >>> isinstance(result, list)
    True
    >>> all(account['passwd_uid'] >= 1000 for account in result)
    True

    :return: List of normalized regular-user dictionaries.
    """
    logins = aslogins(asrecords(read(FILE_PASSWD)))
    passwd = aspasswd(asrecords(read(FILE_PASSWD)))
    shadow = asshadow(asrecords(read(FILE_SHADOW)))
    groups = asmember(asgroups(asrecords(read(FILE_GROUPS))))
    return filter_accounts(logins, passwd, shadow, groups)


# Execute parsing immediately and expose the merged result as a module variable.
result = main()
