import re


class UserQueryString(object):
    author_re = r'author:([^\s]+)'
    tags_re = r'tag:([^\s]+)'
    type_re = r'type:([^\s]+)'
    category_re = r'category:([^\s]+)'

    @staticmethod
    def escape_special(term):
        es_escape_rules = {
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

    def __init__(self, query_string):
        assert type(query_string) == str

        self.query_string = query_string

        self.author = None
        self.tags = []
        self.type = None
        self.category = None

        self.parse()

    def parse(self):
        self.grab_author()
        self.grab_tags()
        self.grab_type()
        self.grab_category()
        self.clean_query_string()

    def grab_author(self):
        matches = re.findall(self.author_re, self.query_string)

        if len(matches):
            self.author = matches[0]

    def grab_tags(self):
        matches = re.findall(self.tags_re, self.query_string)

        if len(matches):
            tags = ','.join(matches)
            self.tags = sorted(list(set([x for x in tags.split(',') if len(x.strip()) > 0])),
                               reverse=False)

    def grab_type(self):
        matches = re.findall(self.type_re, self.query_string)

        if len(matches):
            self.type = matches[0]

    def grab_category(self):
        matches = re.findall(self.category_re, self.query_string)

        if len(matches):
            self.category = matches[0]

    def clean_query_string(self):
        for r in [self.author_re, self.tags_re, self.type_re, self.category_re]:
            self.query_string = re.sub(r, '', self.query_string).strip()

        while '  ' in self.query_string:
            self.query_string = self.query_string.replace('  ', ' ')

        self.query_string = self.escape_special(self.query_string)


if __name__ == "__main__":
    import doctest

    doctest.testmod()
