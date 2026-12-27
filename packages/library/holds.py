"""Waiting lists for books that are out."""


class HoldList:
    def __init__(self):
        self._waiting = {}

    def place(self, isbn, member_number):
        queue = self._waiting.setdefault(isbn, [])
        if member_number in queue:
            raise ValueError("this member is already waiting")
        queue.append(member_number)
        return len(queue)

    def cancel(self, isbn, member_number):
        queue = self._waiting.get(isbn, [])
        if member_number in queue:
            queue.remove(member_number)

    def position(self, isbn, member_number):
        """Return 1 for the next member, or None when not waiting."""
        queue = self._waiting.get(isbn, [])
        if member_number not in queue:
            return None
        return queue.index(member_number) + 1

    def next_member(self, isbn):
        """Take the member who gets the book now off the list."""
        queue = self._waiting.get(isbn, [])
        if not queue:
            return None
        return queue.pop(0)
