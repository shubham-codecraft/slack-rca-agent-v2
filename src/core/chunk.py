from abc import ABC, abstractmethod
from tree_sitter_languages import get_parser


PYTHON_NODE_TYPES = ["function_definition", "class_definition"]


class Chunker(ABC):

    @abstractmethod
    def chunk(self, text: str) -> list[str]:
        """Split the input text into meaningful chunks."""
        pass


class TreeSitterChunker(Chunker):
    """Chunks source code by extracting top-level AST nodes via tree-sitter.
    
    Defaults to Python functions and class definitions. Pass different
    `language` and `node_types` to support other languages without
    modifying this class.
    """

    def __init__(
        self,
        language: str = "python",
        node_types: list[str] = PYTHON_NODE_TYPES,
    ):
        self.parser = get_parser(language)
        self.node_types = node_types

    def chunk(self, code: str) -> list[str]:
        tree = self.parser.parse(bytes(code, "utf8"))
        chunks: list[str] = []
        self._extract(tree.root_node, code, chunks)
        return chunks

    def _extract(self, node, code: str, chunks: list[str]) -> None:
        if node.type in self.node_types:
            chunks.append(code[node.start_byte:node.end_byte])
            return  # don't recurse into already-captured nodes
        for child in node.children:
            self._extract(child, code, chunks)