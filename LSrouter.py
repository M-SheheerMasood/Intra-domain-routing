
"""
LSrouter: Implementation of the Link State Routing Protocol.

This module defines the `LSrouter` class, which inherits from the `Router` class.
The `LSrouter` class is responsible for handling link state updates, packet processing,
and routing decisions in a network simulation. It uses periodic broadcasts to 
propagate the link state to all neighbors.

Class:
    LSrouter: Implements link state routing protocol methods for:
        - Handling packets
        - Managing link changes
        - Periodic updates based on time
        - Debugging
"""

import json
# from collections import defaultdict
from router import Router
from packet import Packet
import dijkstar
# import networkx
# from copy import deepcopy


class LSrouter(Router):
    """Link state routing protocol implementation."""

    def __init__(self, addr, heartbeat_time):
        """
        Initialize the LSrouter instance.

        Args:
            addr: The address of the router.
            heartbeat_time: Time interval for broadcasting link states.
        """
        Router.__init__(self, addr)  # initialize superclass - don't remove
        self.heartbeat_time = heartbeat_time
        self.last_time = 0
        """Hints: initialize local state."""
        # dicts bcz they are goated
        self.conns = {}
        self.db = {self.addr: {}}
        self.nums = {}
        self.curr_seq = 0
        self.fwd = {}

    def update_dijkstra(self):
        # safety check
        g = dijkstar.Graph()
        all_n = set()
        for s, edges in self.db.items():
            all_n.add(s)
            for d, c in edges.items():
                g.add_edge(s, d, c)
                all_n.add(d)
        new_fwd = {}
        for target in all_n:
            if target == self.addr:
                continue
            try:
                # find your dream come true
                p = dijkstar.find_path(g, self.addr, target)
                if len(p.nodes) > 1:
                    nxt = p.nodes[1]
                    for port, info in self.conns.items():
                        n, _ = info
                        if n == nxt:
                            new_fwd[target] = port
                            # break to go to clean up
                            break
            except:
                # no path found so just go on i guess
                continue
        self.fwd = new_fwd

    def bcast(self):
        #let them know i am here YEAH
        self.curr_seq += 1
        msg = {
            "src": self.addr,
            "seq": self.curr_seq,
            "links": {n: c for n, c in self.conns.values()}
        }
        pkt = Packet(Packet.ROUTING, self.addr, "BCAST", content=json.dumps(msg))
        for port in self.conns:
            self.send(port, pkt)

    def handle_packet(self, port, packet: Packet):
        """
        Process an incoming packet.

        Args:
            port: The port on which the packet was received.
            packet: The packet to process.

        If the packet is a normal data packet:
            - Check if the forwarding table contains the packet's destination address.
            - Send the packet based on the forwarding table.
        If the packet is a routing packet:
            - Check the sequence number.
            - If the sequence number is higher and the received link state is different:
                - Update the local copy of the link state.
                - Update the forwarding table.
                - Broadcast the packet to other neighbors.
        """
        if packet.is_traceroute():
            if packet.dstAddr in self.fwd:
                self.send(self.fwd[packet.dstAddr], packet)
        elif packet.isRouting():
            # getting the info
            try:
                lsa = json.loads(packet.content)
                s = lsa["src"]
                sq = lsa["seq"]
                if sq > self.nums.get(s, -1):
                    self.nums[s] = sq
                    self.db[s] = lsa["links"]
                    for p in self.conns:
                        if p != port:
                            self.send(p, packet)
                    self.update_dijkstra()
            except:
                pass

    def handle_new_link(self, port, endpoint, cost):
        """
        Handle the establishment of a new link.

        Args:
            port: The port number of the new link.
            endpoint: The endpoint address of the new link.
            cost: The cost of the new link.

        This method should:
            - Update the forwarding table.
            - Broadcast the new link state of this router to all neighbors.
        """
        self.conns[port] = (endpoint, cost)
        self.db[self.addr][endpoint] = cost
        #updating
        self.bcast()
        self.update_dijkstra()

    def handle_remove_link(self, port):
        """
        Handle the removal of a link.

        Args:
            port: The port number of the removed link.

        This method should:
            - Update the forwarding table.
            - Broadcast the new link state of this router to all neighbors.
        """
        if port in self.conns:
            n, _ = self.conns[port]
            # clean up
            del self.conns[port]
            if n in self.db[self.addr]:
                del self.db[self.addr][n]
        self.bcast()
        self.update_dijkstra()

    def handle_time(self, time_milli_secs):
        """
        Handle periodic tasks based on the current time.

        Args:
            time_milli_secs: The current time in milliseconds.

        If the time since the last broadcast exceeds the heartbeat interval:
            - Broadcast the link state of this router to all neighbors.
        """
        if time_milli_secs - self.last_time >= self.heartbeat_time:
            self.last_time = time_milli_secs
            self.bcast()

    def debug_string(self):
        """
        Generate a string for debugging in the network visualizer.

        Returns:
            str: A debug string representing the router's state.
        """
        return ""
# low key these are for pylint
# pls just a lil more
# should be goof