def youtube(url):
    print(
        """<iframe width="560" height="315" """
        + """src="https://www.youtube.com/embed/{}" """
        .format(url[url.index('=')+1:])
        +"""frameborder="0" allowfullscreen></iframe>"""
    )
