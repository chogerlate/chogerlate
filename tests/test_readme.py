import os
import re

def test_readme_structure_and_links():
    readme_path = os.path.join(os.path.dirname(__file__), "..", "README.md")
    assert os.path.exists(readme_path)

    with open(readme_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Must contain the 3 terminal sections in exact order: whoami -> contributions -> contact
    idx_whoami = content.find("chogerlate@github ~ $ whoami")
    idx_contrib = content.find("chogerlate@github ~ $ ./contributions.sh --isometric")
    idx_contact = content.find("chogerlate@github ~ $ ./contact.sh")
    assert idx_whoami != -1
    assert idx_contrib != -1
    assert idx_contact != -1
    assert idx_whoami < idx_contrib < idx_contact

    # Must reference the 3 primary SVGs
    assert 'src="./chogerlate-ascii.svg"' in content
    assert 'src="./info-card.svg"' in content
    assert 'src="./contrib-heatmap.svg"' in content

    # Check image width alignment (370 + 490 table cells, 860 isometric graph)
    assert 'width="370"' in content
    assert 'width="490"' in content
    assert 'width="860"' in content

    # Contact links
    assert "https://siwarat-laoprom-portfolio.vercel.app/#/recruiter" in content
    assert "https://www.linkedin.com/in/siwarat-laoprom/" in content
    assert "mailto:siwarat.laoprom.forwork@gmail.com" in content

    # Check balanced HTML tags
    div_opens = len(re.findall(r"<div\b", content, re.I))
    div_closes = len(re.findall(r"</div>", content, re.I))
    assert div_opens == div_closes

    table_opens = len(re.findall(r"<table\b", content, re.I))
    table_closes = len(re.findall(r"</table>", content, re.I))
    assert table_opens == table_closes
