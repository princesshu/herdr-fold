"""What Cmd+V pastes, read from the Mac's pasteboard as Ghostty reads it: the paths of files copied in the Finder, each
escaped for a shell, else the text; without the control characters a paste must never carry (its own end mark's Esc
among them). AppKit through ctypes: a few milliseconds, in any locale, and nothing of it in an argument or a file."""
import re

BOARD = None                                      # the general one; the tests' and the demos' own by its name
ESCAPED = re.compile(r"""([\\ ()\[\]{}<>"'`!#$&;|*?])""")                         # Ghostty's own list, the tab apart
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")


def appkit():
    """send(returns, receiver, selector, *args): one Objective-C message; and cls(name): a class."""
    import ctypes
    import ctypes.util

    objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))
    ctypes.cdll.LoadLibrary(ctypes.util.find_library("AppKit"))
    for function in (objc.objc_getClass, objc.sel_registerName):
        function.restype, function.argtypes = ctypes.c_void_p, [ctypes.c_char_p]
    address = ctypes.cast(objc.objc_msgSend, ctypes.c_void_p).value

    def send(returns, receiver, selector, *args):
        kinds = [ctypes.c_char_p if isinstance(arg, bytes) else ctypes.c_void_p for arg in args]
        call = ctypes.CFUNCTYPE(returns, ctypes.c_void_p, ctypes.c_void_p, *kinds)(address)
        return call(receiver, objc.sel_registerName(selector), *args)
    return send, lambda name: objc.objc_getClass(name)


def pasteboard():
    """(files' paths and other links, text) on the pasteboard; ([], "") for a picture alone, or nothing."""
    from ctypes import c_bool, c_char_p, c_long, c_void_p
    send, cls = appkit()

    def string(words):
        return send(c_void_p, cls(b"NSString"), b"stringWithUTF8String:", words.encode())

    def said(found):
        return (send(c_char_p, found, b"UTF8String") or b"").decode("utf-8", "replace") if found else ""

    pool = send(c_void_p, send(c_void_p, cls(b"NSAutoreleasePool"), b"alloc"), b"init")
    try:
        board = send(c_void_p, cls(b"NSPasteboard"), b"pasteboardWithName:", string(BOARD)) if BOARD else \
            send(c_void_p, cls(b"NSPasteboard"), b"generalPasteboard")
        kinds = send(c_void_p, cls(b"NSArray"), b"arrayWithObject:", cls(b"NSURL"))
        urls = send(c_void_p, board, b"readObjectsForClasses:options:", kinds, None)
        links = []
        for n in range(send(c_long, urls, b"count") if urls else 0):
            url = send(c_void_p, urls, b"objectAtIndex:", n)
            file = send(c_bool, url, b"isFileURL")
            links.append((file, said(send(c_void_p, url, b"path" if file else b"absoluteString"))))
        return links, said(send(c_void_p, board, b"stringForType:", string("public.utf8-plain-text")))
    finally:
        send(None, pool, b"drain")


def clean(text):
    """TEXT without what no paste may carry: each control character a space, as Ghostty has it."""
    return CONTROL.sub(" ", text)


def path(name):
    """A file's path NAME as one word of a shell's line, a control character in it as a shell writes one ($'\\012'): a
    line break as it is would end the line, a space in its place the word."""
    return re.sub(r"[\x00-\x1f\x7f-\x9f]", lambda found: "$'%s'" % "".join(
        f"\\{byte:03o}" for byte in found.group().encode()), ESCAPED.sub(r"\\\1", name))


def read():
    """The pasteboard's text as Cmd+V pastes it; "" where there is none."""
    links, text = pasteboard()
    return clean(" ".join(path(words) if file else words for file, words in links) or text)
