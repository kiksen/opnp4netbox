import re

# marks the question of 'install remove inactive' when there is something to remove
PROMPT = "Do you want to remove the above files"

# the device confirms every deleted file: "Deleting file /flash/x.pkg ... done."
RE_DELETED = re.compile(r"^Deleting file\s+(\S+)\s+\.\.\.\s+done\.?\s*$", re.MULTILINE)

# last line of a finished command. "SUCCESS: Files deleted." is also printed when
# there was nothing to delete, so it says nothing about the files.
SUCCESS = "SUCCESS: install_remove"
NOTHING_TO_CLEAN = "Nothing to clean"

# the answer of the device if the request has no dialogue (it reports success="1")
NON_INTERACTIVE = "cannot execute in non-interactive context"

# a file line below "The following files will be deleted:": "    [R0]: /flash/x.pkg"
RE_FILE_LINE = re.compile(r"^\s*\[\w+\]:\s+(\S+)\s*$")


def parse_files_to_delete(text: str) -> list[str]:
    """
    Files the device announces in the output of 'install remove inactive':

    The following files will be deleted:
        [R0]: /flash/cat9k_lite_iosxe.17.15.06.SPA.conf
        [R0]: /flash/cat9k_lite-rpbase.17.15.06.SPA.pkg

    Do you want to remove the above files? [y/n]

    The files that are in use ("File is in use, will not delete.") are listed
    above that block and are not returned.
    """
    files: list[str] = []
    in_block = False
    for line in text.splitlines():
        if "will be deleted" in line:
            in_block = True
            continue
        if not in_block:
            continue
        match = RE_FILE_LINE.match(line)
        if match:
            files.append(match.group(1))
        elif line.strip():
            # first other text line ends the block (the question)
            break
    return files


def has_prompt(text: str) -> bool:
    """True if the device asked whether it should remove the files."""
    return PROMPT in text


def parse_deleted_files(text: str) -> list[str]:
    """Files the device reports as deleted ("Deleting file ... done.")."""
    return RE_DELETED.findall(text)


def install_succeeded(text: str) -> bool:
    """True if the command ended with 'SUCCESS: install_remove'."""
    return SUCCESS in text


def nothing_to_clean(text: str) -> bool:
    """True if the device found no inactive files (it does not ask anything then)."""
    return NOTHING_TO_CLEAN in text


def refused_as_non_interactive(text: str) -> bool:
    """True if the device refused the command because the request has no dialogue."""
    return NON_INTERACTIVE in text
