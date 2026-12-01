#!/usr/bin/env python3
"""Add or update a plugin entry in an IntelliJ custom plugin repository
descriptor (updatePlugins.xml). Entries of other plugins are kept, so one
file can serve several plugins.

usage: repo_xml.py path/to/plugin.xml DOWNLOAD_URL path/to/updatePlugins.xml
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

plugin_xml, url, repo_file = sys.argv[1], sys.argv[2], Path(sys.argv[3])

plugin = ET.parse(plugin_xml).getroot()
pid = plugin.findtext("id").strip()

repo = ET.parse(repo_file).getroot() if repo_file.exists() else ET.Element("plugins")
for old in repo.findall("plugin"):
    if old.get("id") == pid:
        repo.remove(old)

entry = ET.SubElement(repo, "plugin", id=pid, url=url,
                      version=plugin.findtext("version").strip())
idea = plugin.find("idea-version")
ET.SubElement(entry, "idea-version", dict(idea.attrib) if idea is not None else {})
for tag in ("name", "vendor", "description"):
    ET.SubElement(entry, tag).text = (plugin.findtext(tag) or "").strip()

repo[:] = sorted(repo.findall("plugin"), key=lambda p: p.get("id"))
ET.indent(repo)
repo_file.write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                     + ET.tostring(repo, encoding="unicode") + "\n")
print(f"updated {repo_file}: {pid} {entry.get('version')}")
