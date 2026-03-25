"""
Rate limiter for API calls.
"""

import time
from typing import List


class RateLimiter:
    """Manages rate limiting for API calls."""
    
    def __init__(self, max_requests: int = 50, window_seconds: int = 60, daily_limit: int = 14400):
        """
        Initialize rate limiter.
        
        Args:
            max_requests: Maximum requests per window
            window_seconds: Time window in seconds
            daily_limit: Daily request limit
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.daily_limit = daily_limit
        self.request_times: List[float] = []
        self.request_count = 0
    
    def wait_if_needed(self):
        """Wait if rate limit is approaching."""
        current_time = time.time()
        
        # Remove requests older than window
        self.request_times = [t for t in self.request_times if current_time - t < self.window_seconds]
        
        # If at limit, wait
        if len(self.request_times) >= self.max_requests:
            oldest_request = self.request_times[0]
            wait_time = self.window_seconds - (current_time - oldest_request) + 2
            if wait_time > 0:
                print(f"[*] Approaching rate limit ({len(self.request_times)}/{self.max_requests}). Waiting {wait_time:.1f} seconds...")
                time.sleep(wait_time)
                current_time = time.time()
                self.request_times = [t for t in self.request_times if current_time - t < self.window_seconds]
        
        # Add delay between requests to avoid rate limits
        if len(self.request_times) > 0:
            time_since_last = current_time - self.request_times[-1] if self.request_times else 0
            min_delay = 1.2  # Increased delay to 1.2 seconds between requests
            if time_since_last < min_delay:
                time.sleep(min_delay - time_since_last)
        
        # Track this request
        self.request_times.append(time.time())
    
    def record_request(self):
        """Record a successful API request."""
        self.request_count += 1
    
    def check_daily_limit(self) -> bool:
        """Check if daily limit is reached."""
        if self.request_count >= self.daily_limit:
            print(f"[!] Daily limit reached ({self.daily_limit} requests). Please wait until tomorrow or use paid tier.")
            return True
        return False
    
    def clear_tracking(self):
        """Clear request tracking (useful after rate limit errors)."""
        self.request_times = []
