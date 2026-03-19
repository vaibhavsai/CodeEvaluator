import bisect

def longest_increasing_subsequence(arr):
    if not arr:
        return 0
    tails = []
    for x in arr:
        pos = bisect.bisect_left(tails, x)
        if pos == len(tails):
            tails.append(x)
        else:
            tails[pos] = x
    return len(tails)

n = int(input())
arr = list(map(int, input().split()))
print(longest_increasing_subsequence(arr))
