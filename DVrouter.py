"""
DVrouter: Implementation of the Distance Vector Routing Protocol.

This module defines the `DVrouter` class, which inherits from the `Router` class.
The `DVrouter` class is responsible for handling distance vector updates, packet
processing, and routing decisions in a network simulation. It uses periodic
broadcasts to propagate the distance vector to all neighbors.

Class:
    DVrouter: Implements distance vector routing protocol methods for:
        - Handling packets
        - Managing link changes
        - Periodic updates based on time
        - Debugging
"""

import json
# from collections import defaultdict
from router import Router
from packet import Packet
# import dijkstar
# import networkx
# from copy import deepcopy


class DVrouter(Router):
    """
    Distance Vector Routing Protocol Implementation.

    Handles distance vector updates, packet processing, and routing decisions.
    """

    def __init__(self, addr, heartbeat_time):
        """
        Initialize the DVrouter instance.

        Args:
            addr: The address of the router.
            heartbeat_time: Time interval for broadcasting distance vectors.
        """
        Router.__init__(self, addr)  # initialize superclass - don't remove
        self.heartbeat_time = heartbeat_time
        self.last_time = 0
        """Hints: initialize local state."""
        # local state
        # dicts for storing
        self.conns = {} 
        self.my_dist = {self.addr: 0}
        self.fwd = {}
        self.known_dvs = {}
        # bound
        self.limit = 16

    def calc_routes(self):
        # safety check
        updated_dv = {self.addr: 0}
        updated_fwd = {}
        for port, info in self.conns.items():
            n, c = info
            if c < updated_dv.get(n, self.limit):
                updated_dv[n] = c
                updated_fwd[n] = port
        # relaxing edges yk
        for port, info in self.conns.items():
            n, c = info
            if n in self.known_dvs:
                for dest, d_cost in self.known_dvs[n].items():
                    sum_cost = c + d_cost
                    if sum_cost < self.limit and sum_cost < updated_dv.get(dest, self.limit):
                        updated_dv[dest] = sum_cost
                        updated_fwd[dest] = port
        self.my_dist = updated_dv
        self.fwd = updated_fwd

    def bcast(self):
        for port, info in self.conns.items():
            n, _ = info
            to_send = {}
            for dest, cst in self.my_dist.items():
                # poisoned reverse mmm
                if self.fwd.get(dest) == port and dest != n:
                    to_send[dest] = self.limit
                else:
                    to_send[dest] = cst
            pkt = Packet(Packet.ROUTING, self.addr, n, content=json.dumps(to_send))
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
            - Check if the received distance vector is different.
            - If the received distance vector is different:
                - Update the local copy of the distance vector.
                - Update the distance vector of this router.
                - Update the forwarding table.
                - Broadcast the distance vector of this router to neighbors.
        """
        if packet.is_traceroute():
            if packet.dstAddr in self.fwd:
                self.send(self.fwd[packet.dstAddr], packet)
        elif packet.isRouting():
            # getting the info from the message
            try:
                data = json.loads(packet.content)
                self.known_dvs[packet.srcAddr] = data
                self.calc_routes()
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
            - Update the distance vector of this router.
            - Update the forwarding table.
            - Broadcast the distance vector of this router to neighbors.
        """
        self.conns[port] = (endpoint, cost)
        self.calc_routes()

    def handle_remove_link(self, port):
        """
        Handle the removal of a link.

        Args:
            port: The port number of the removed link.

        This method should:
            - Update the distance vector of this router.
            - Update the forwarding table.
            - Broadcast the distance vector of this router to neighbors.
        """
        if port in self.conns:
            n, _ = self.conns[port]
            # clean up
            del self.conns[port]
            if n in self.known_dvs:
                del self.known_dvs[n]
                
        self.calc_routes()

    def handle_time(self, time_milli_secs):
        """
        Handle periodic tasks based on the current time.

        Args:
            time_milli_secs: The current time in milliseconds.

        If the time since the last broadcast exceeds the heartbeat interval:
            - Broadcast the distance vector of this router to neighbors.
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
