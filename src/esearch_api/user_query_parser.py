import re


class UserQueryString(object):
    author_re = r'author:([^\s]+)'
    tags_re = 'tag:([^\s]+)'

    @staticmethod
    def escape_special(term):
        es_escape_rules = {
            '*': r'\*',
            '&': r'\&',
            '|': r'\|',
            '!': r'\!',
            '{': r'\{',
            '}': r'\}',
            '[': r'\[',
            ']': r'\]',
            '^': r'\^',
            '~': r'\~',
            '?': r'\?',
            ':': r'\:',
            ';': r'\;'
        }

        def es_escaped_seq(term):
            for char in term:
                if char in es_escape_rules.keys():
                    yield es_escape_rules[char]
                else:
                    yield char

        term = term.replace('\\', r'\\')
        return "".join([nextStr for nextStr in es_escaped_seq(term)])

    def __init__(self, query_string, allow_all=False):
        assert type(query_string) == str

        assert type(allow_all) == bool

        self.query_string = query_string
        self.allow_all = allow_all

        self.authors = []
        self.tags = []

        self.parse()

    def parse(self):
        self.grab_authors()
        self.grab_tags()
        self.clean_query_string()

    def grab_authors(self):
        matches = re.findall(self.author_re, self.query_string)

        if len(matches):
            authors = ','.join(matches)
            self.authors = sorted(list(set([x for x in authors.split(',') if len(x.strip()) > 0])),
                                  reverse=False)

    def grab_tags(self):
        matches = re.findall(self.tags_re, self.query_string)

        if len(matches):
            tags = ','.join(matches)
            self.tags = sorted(list(set([x for x in tags.split(',') if len(x.strip()) > 0])),
                               reverse=False)

    def clean_query_string(self):
        for r in [self.author_re, self.tags_re]:
            self.query_string = re.sub(r, '', self.query_string).strip()

        while '  ' in self.query_string:
            self.query_string = self.query_string.replace('  ', ' ')

        self.query_string = self.escape_special(self.query_string)

        if self.query_string == '*' and not self.allow_all:
            self.query_string = ''


if __name__ == "__main__":
    import doctest

    doctest.testmod()
