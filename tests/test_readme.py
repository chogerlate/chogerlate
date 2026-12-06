import os
import re

def test_readme_structure_and_links():
    readme_path = os.path.join(os.path.dirname(__file__), "..", "README.md")
    assert os.path.exists(readme_path)

    with open(readme_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Clean 3-part layout: ASCII + name -> isometric contrib graph -> contact links
    idx_ascii = content.find("chogerlate-ascii.svg")
    idx_name = content.find("## Siwarat Laoprom")
    idx_contrib = content.find("contrib-heatmap.svg")
    idx_contact = content.find("siwarat-laoprom-portfolio.vercel.app")
    assert idx_ascii != -1
    assert idx_name != -1
    assert idx_contrib != -1
    assert idx_contact != -1
    assert idx_ascii < idx_name < idx_contrib < idx_contact

    # Widths and clean markup (no table borders)
    assert 'width="240"' in content
    assert 'width="860"' in content
    assert "<table" not in content.lower()

    # Contact links
    assert "https://siwarat-laoprom-portfolio.vercel.app/#/recruiter" in content
    assert "https://www.linkedin.com/in/siwarat-laoprom/" in content
    assert "mailto:siwarat.laoprom.forwork@gmail.com" in content
    assert "https://medium.com/@siwaratlaoprom" in content
    assert "https://instagram.com/chogerlatte" in content

    # Balanced div tags
    div_opens = len(re.findall(r"<div\b", content, re.I))
    div_closes = len(re.findall(r"</div>", content, re.I))
    assert div_opens == div_closes
