#!/usr/bin/env python3
"""Scene graph written for Godot: sprite nodes, collision shapes, lights and emitters, saved as art/built.json."""
import os

import art


class Graph:
    """Collects everything main.gd instantiates; sprite files land in `out`."""

    def __init__(self, out, top=None):
        self.out, self.top = out, top
        self.nodes, self.collide, self.lights, self.emit = [], [], [], []
        os.makedirs(out, exist_ok=True)

    def layer_at(self, x, y, layer):
        """'ysort' nodes standing on the plateau move to the plateau group (drawn under the cliff face)."""
        if layer == 'ysort' and self.top is not None:
            h, w = self.top.shape
            if 0 <= int(y) < h and 0 <= int(x) < w and self.top[int(y), int(x)]:
                return 'plateau'
        return layer

    def add(self, name, S, pivot, x, y, layer='ysort', shape=None, sway=0.0, **kw):
        """Save a Sprite and place it so its pivot sits on world point (x, y)."""
        files, _ = S.save(os.path.join(self.out, name))
        px, py = pivot
        self.nodes.append(dict(name=name, files=files, x=int(x - px), y=int(y - py), sort=int(y),
                               layer=self.layer_at(x, y, layer), w=S.w, h=S.h, sway=sway, **kw))
        if shape:
            self.collide.append(shape)

    def add_files(self, name, files, size, pivot, x, y, layer='ysort', shape=None, sway=0.0):
        """Place sprite files written elsewhere (pixel-foliage) so the pivot sits on (x, y)."""
        self.nodes.append(dict(name=name, files=files, x=int(x - pivot[0]), y=int(y - pivot[1]), sort=int(y),
                               layer=self.layer_at(x, y, layer), w=size[0], h=size[1], sway=sway))
        if shape:
            self.collide.append(shape)

    def image(self, name, im, x, y, layer, sort=-900):
        """Place a ready RGBA image (ground shade, decals) unlit."""
        im.save(os.path.join(self.out, name + '.png'))
        self.nodes.append(dict(name=name, files={'albedo': name + '.png'}, x=int(x), y=int(y), sort=sort,
                               layer=layer, w=im.width, h=im.height, sway=0.0))

    def light(self, kind, x, y, color, energy, radius, z, **kw):
        self.lights.append(dict(kind=kind, x=x, y=y, color=list(color), energy=energy, radius=radius, z=z, **kw))

    def emitter(self, kind, x, y, **kw):
        self.emit.append(dict(kind=kind, x=x, y=y, **kw))

    def save(self, **scene):
        scene.update(nodes=self.nodes, collide=self.collide, lights=self.lights, emit=self.emit)
        art.write_json(os.path.join(self.out, 'built.json'), scene)
