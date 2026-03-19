from functools import lru_cache

def lis(arr):
    @lru_cache(maxsize=None)
    def solve(prev_idx, curr_idx):
        if curr_idx == len(arr):
            return 0
        take = 0
        if prev_idx == -1 or arr[prev_idx] < arr[curr_idx]:
            take = 1 + solve(curr_idx, curr_idx + 1)
        skip = solve(prev_idx, curr_idx + 1)
        return max(take, skip)
    return solve(-1, 0)

n = int(input())
arr = tuple(map(int, input().split()))
print(lis(arr))
