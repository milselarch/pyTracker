import collections
import string
import random
import copy


def randstr(N=16):
    return ''.join(random.choices(
        string.ascii_letters + string.digits, k=N
    ))


def kwargify(*args, **kwargs):
    return args, kwargs


class ReadSafeDict(dict):
    def __getitem__(self, item):
        try:
            return super().__getitem__(item)
        except KeyError:
            return None

    def __setitem__(self, key, value):
        assert value is not None
        super().__setitem__(key, value)


class Dict(dict):
    def extend(self, other, overwrite=False):
        """
        basically dict.update(other), but keys
        from other cannot already be present
        """
        for key in other:
            assert overwrite or (key not in self)
            self[key] = other[key]


class Boolean(object):
    def __init__(self, value=True):
        assert type(value) is bool
        self.value = value

    def set(self):
        self.value = True

    def unset(self):
        self.value = False

    def __bool__(self):
        return self.value

    def __eq__(self, other):
        return self.value == other


class Enum(object):
    def __init__(self, *names):
        self.names = names
        self.loopIndex = None

    def __getattr__(self, item):
        # print("INDEX ATTR", item, self.names)
        self.names.index(item)
        return item

    def __contains__(self, name):
        return name in self.names

    def __len__(self):
        return len(self.names)

    def __iter__(self):
        self.loopIndex = 0
        return self

    def __next__(self):
        if self.loopIndex < len(self):
            result = self.names[self.loopIndex]
            self.loopIndex += 1
            return result
        else:
            raise StopIteration


# https://stackoverflow.com/questions/2703599/what-would-a-frozen-dict-be
class FrozenDict(collections.Mapping):
    """Don't forget the docstrings!!"""

    def __init__(self, _freeze=True, _template=None, **kwargs):
        for key in kwargs.keys():
            assert not key.startswith('_')

        self._d = dict(**kwargs)
        self.loopIndex = None
        self.frozen = _freeze
        self.template = None
        self._hash = None

        if _template is not None:
            self.loadTemplate(_template)

    def loadTemplate(self, template, default=None):
        assert not self.frozen
        assert isinstance(template, Enum)
        assert self._d == {}

        for name in template:
            self._d[name] = default

    def freeze(self):
        self.frozen = True

    def raw(self):
        return copy.deepcopy(self._d)

    def __iter__(self):
        return iter(self._d)

    def __len__(self):
        return len(self._d)

    def __getitem__(self, key):
        return self._d[key]

    def __setitem__(self, key, value):
        assert not self.frozen
        self._d[key] = value

    def __str__(self):
        return str(self._d)

    def __repr__(self):
        return f"{self.__class__.__name__}({self._d})"

    def __contains__(self, item):
        return item in self._d

    def __hash__(self):
        # It would have been simpler and maybe more obvious to
        # use hash(tuple(sorted(self._d.iteritems()))) from this discussion
        # so far, but this solution is O(n). I don't know what kind of
        # n we are going to run into, but sometimes it's hard to resist the
        # urge to optimize when it will gain improved algorithmic performance.
        if self._hash is None:
            self._hash = 0
            for pair in self.iteritems():
                self._hash ^= hash(pair)

        return self._hash