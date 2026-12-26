from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    "diagnosis.html",
    "roadmap.html",
    "methodologies.html",
    "antipatterns.html",
    "openspec.html",
    "course-openspec.html",
    "glossary.html",
]

GUIDE_URL = "https://agentic-ops.ru/documents/ru/whitepaper_full_ru.pdf"
CONCEPT_AUTHOR = "Кирилл Меньшов"
COPYRIGHT_HOLDER = "ПАО Сбербанк"
DEVELOPER_NICK = "xsa-dev"
RIGHTSHOLDER_URL = "https://agentic-ops.ru/ru/"
LEGAL_INFO_URL = "https://agentic-ops.ru/ru/legal-info"


class FooterParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.footer_attrs = None
        self.in_footer = 0
        self.footer_text = ""
        self.links = []
        self._current_link = None

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "footer" and "data-site-footer" in attrs_dict:
            self.footer_attrs = attrs_dict
            self.in_footer = 1
        elif self.in_footer > 0:
            self.in_footer += 1
            if tag == "a":
                self._current_link = {"attrs": attrs_dict, "text": ""}
        if tag in {"br", "img", "meta", "link", "input", "hr"}:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if self.in_footer > 0:
            self.footer_text += " " + data
        if self._current_link is not None:
            self._current_link["text"] += data

    def handle_endtag(self, tag):
        if self._current_link is not None and tag == "a":
            self.links.append(self._current_link)
            self._current_link = None
        if self.in_footer > 0:
            self.in_footer -= 1


def parse_page(page_name):
    parser = FooterParser()
    content = (ROOT / "web" / page_name).read_text(encoding="utf-8")
    parser.feed(content)
    return parser


@pytest.mark.parametrize("page", PAGES)
def test_page_renders_shared_semantic_footer(page):
    parsed = parse_page(page)
    assert parsed.footer_attrs is not None, f"{page} missing <footer data-site-footer>"

    # Check link to whitepaper guide
    guide_links = [
        link for link in parsed.links
        if link["attrs"].get("href") == GUIDE_URL
    ]
    assert len(guide_links) >= 1, f"{page} missing link to {GUIDE_URL}"
    assert any("Руководство по генеративной разработке ПО" in link["text"] for link in guide_links), (
        f"{page} link text does not contain 'Руководство по генеративной разработке ПО'"
    )

    # Check attribution
    text = " ".join(parsed.footer_text.split())
    assert CONCEPT_AUTHOR in text, f"{page} missing concept author '{CONCEPT_AUTHOR}'"
    assert COPYRIGHT_HOLDER in text, f"{page} missing copyright holder '{COPYRIGHT_HOLDER}'"
    assert DEVELOPER_NICK in text, f"{page} missing developer attribution '{DEVELOPER_NICK}'"

    # Check attribution links (agentic-ops.ru/ru/, legal-info, and github.com/xsa-dev)
    aipdlc_links = [link for link in parsed.links if link["attrs"].get("href") == RIGHTSHOLDER_URL]
    assert len(aipdlc_links) >= 1, f"{page} missing link to {RIGHTSHOLDER_URL} in footer"
    assert any(link["attrs"].get("target") == "_blank" and "noopener" in link["attrs"].get("rel", "") for link in aipdlc_links)

    legal_links = [link for link in parsed.links if link["attrs"].get("href") == LEGAL_INFO_URL]
    assert len(legal_links) >= 1, f"{page} missing link to {LEGAL_INFO_URL} in footer"
    assert any(link["attrs"].get("target") == "_blank" and "noopener" in link["attrs"].get("rel", "") for link in legal_links)

    gh_links = [link for link in parsed.links if "github.com/xsa-dev" in link["attrs"].get("href", "")]
    assert len(gh_links) >= 1, f"{page} missing link to https://github.com/xsa-dev in footer"

    # Check disclaimer
    assert "Отказ от ответственности:" in text or "отказ от ответственности" in text.lower(), (
        f"{page} missing disclaimer text"
    )
    assert "некоммерческ" in text.lower(), f"{page} missing non-commercial indicator in disclaimer"

    # Check fork trigger button in footer guide
    raw_content = (ROOT / "web" / page).read_text(encoding="utf-8")
    assert 'class="site-footer__fork-btn"' in raw_content, f"{page} missing site-footer__fork-btn in footer"
    assert "data-books-fork-trigger" in raw_content, f"{page} missing data-books-fork-trigger in footer"


@pytest.mark.parametrize('page', PAGES + ['index.html'])
def test_strategy_document(page):
    html = (ROOT / 'web' / page).read_text(encoding='utf-8')
    url = 'https://www.sberbank.com/common/img/uploaded/files/info/strategiya2029.pdf'
    expected = int(page in PAGES)
    assert html.count(url) == html.count('class="strategy-2029"') == expected
    if expected:
        row = html.split('<div class="strategy-2029">')[1].split('</div>', 1)
        assert row[1].lstrip().startswith('<footer data-site-footer')
        assert row[0].count('<a ') == 1
        assert f'href="{url}" target="_blank" rel="noopener"' in row[0]
        assert 'aria-label="Стратегия Сбера 2029, официальный документ PDF (откроется в новой вкладке)"' in row[0]
        assert 'Официальный документ · PDF' in row[0]
