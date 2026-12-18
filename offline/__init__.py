"""Offline version of the experiment on FEVER, with no web search involved.

Retrieval is plain BM25 keyword search over Wikipedia, and the results are
scored against FEVER's human labels instead of Claude's own judgments.
"""
