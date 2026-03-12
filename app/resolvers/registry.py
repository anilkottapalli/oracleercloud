from __future__ import annotations

from typing import Any, Dict

from app.resolvers.ap import APResolver
from app.resolvers.base import BaseModuleResolver, ResolverRegistry
from app.resolvers.gl import GLResolver
from app.resolvers.po import POResolver


class EntityResolverService:
    def __init__(self, registry_path: str) -> None:
        self.registry = ResolverRegistry(registry_path)

    def resolve(self, module: str, entities: Dict[str, Any]) -> Dict[str, Any]:
        resolver = self._resolver_for(module)
        return resolver.resolve(entities)

    def _resolver_for(self, module: str) -> BaseModuleResolver:
        module_name = str(module or '').upper()
        config = self.registry.module_config(module_name)
        if module_name == 'GL':
            return GLResolver(module_name, config)
        if module_name == 'AP':
            return APResolver(module_name, config)
        if module_name == 'PO':
            return POResolver(module_name, config)
        return BaseModuleResolver(module_name, config)
