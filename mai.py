import time
import random
import logging
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("instagram_bot.log"),
        logging.StreamHandler()
    ]
)

class InstagramBot:
    def __init__(self):
        """
        Initialize the Instagram bot to work with an already open Instagram session
        """
        try:
            # Setup Chrome driver
            options = webdriver.ChromeOptions()
            options.add_argument("--disable-notifications")
            # Add option to use existing Chrome session
            options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
            self.driver = webdriver.Chrome(options=options)
            
            # Max wait time for elements to load (seconds)
            self.wait_time = 15  # Increased wait time
            
            logging.info("Successfully connected to existing Chrome session")
            # Log the current URL to confirm we're on the right page
            logging.info(f"Current page: {self.driver.current_url}")
        except Exception as e:
            logging.error(f"Failed to initialize bot: {str(e)}")
            raise
    
    def load_mentions(self, filename):
        """
        Load mentions from a file
        
        Args:
            filename (str): Path to the mentions file
            
        Returns:
            list: List of mentions
        """
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                # Read mentions, strip whitespace, and filter out empty lines
                mentions = [line.strip() for line in f.readlines() if line.strip()]
                
            # Remove any leading '//' comments
            mentions = [mention for mention in mentions if not mention.startswith('//')]
                
            logging.info(f"Loaded {len(mentions)} mentions from {filename}")
            return mentions
        except Exception as e:
            logging.error(f"Failed to load mentions: {str(e)}")
            return []
    
    def find_and_click_comment_box(self):
        """
        Find and click on the comment box using various possible selectors
        
        Returns:
            WebElement or None: The comment input element if found, None otherwise
        """
        comment_selectors = [
            "//textarea[@placeholder='Add a comment…']",
            "//textarea[contains(@placeholder, 'comment')]",
            "//form[contains(@class, 'x1i10hfl')]//textarea",
            "//textarea[@aria-label='Add a comment…']",
            "//div[@role='button'][contains(.,'Comment')]",
            "//span[text()='Add a comment…']",
            "//section/div/form/textarea",
            "//section//form//textarea"
        ]
        
        for selector in comment_selectors:
            try:
                logging.info(f"Trying selector: {selector}")
                
                comment_input = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.XPATH, selector))
                )
                
                # Try to click it
                try:
                    comment_input.click()
                    logging.info(f"Successfully found and clicked using selector: {selector}")
                    return comment_input
                except:
                    # If direct click fails, try JavaScript click
                    try:
                        self.driver.execute_script("arguments[0].click();", comment_input)
                        logging.info(f"Successfully found and clicked using JS with selector: {selector}")
                        return comment_input
                    except Exception as e:
                        logging.warning(f"JS click failed for selector {selector}: {str(e)}")
                        continue
            except Exception as e:
                logging.warning(f"Selector {selector} failed: {str(e)}")
                continue
                
        # If we get here, none of the selectors worked
        logging.error("Could not find comment input field with any of the selectors")
        return None
        
    def comment_with_mentions(self, mentions_batch):
        """
        Post a comment with the given batch of mentions
        
        Args:
            mentions_batch (list): List of mentions to include in the comment
            
        Returns:
            bool: True if comment was posted successfully, False otherwise
        """
        try:
            # Find and click the comment box
            comment_input = self.find_and_click_comment_box()
            
            if not comment_input:
                return False
                
            # Prepare the comment with mentions
            comment = ' '.join(mentions_batch)
            
            # Wait a bit after clicking
            time.sleep(2)
            
            # Clear existing text if any
            try:
                comment_input.clear()
            except:
                pass
                
            # Try different approaches to enter text
            try:
                # Method 1: Standard send_keys
                comment_input.send_keys(comment)
                logging.info("Entered comment using standard send_keys")
            except Exception as e:
                logging.warning(f"Standard send_keys failed: {str(e)}")
                try:
                    # Method 2: JavaScript executor
                    self.driver.execute_script("arguments[0].value = arguments[1]", comment_input, comment)
                    logging.info("Entered comment using JavaScript")
                except Exception as e2:
                    logging.error(f"Both text entry methods failed: {str(e2)}")
                    return False
            
            # Wait a bit after typing
            time.sleep(2)
            
            # Look for post button
            post_button_selectors = [
                "//div[text()='Post']",  # Let's try the one that worked first
                "//form[contains(@class, 'x1i10hfl')]//div[contains(@class, 'x1i10hfl')][text()='Post']",
                "//button[text()='Post']",
                "//button[@type='submit']",
                "//button[contains(text(), 'Post')]"
            ]
            
            for selector in post_button_selectors:
                try:
                    logging.info(f"Trying post button selector: {selector}")
                    post_button = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    
                    # Try regular click
                    try:
                        post_button.click()
                        logging.info(f"Successfully clicked post button using selector: {selector}")
                        break
                    except:
                        # Try JavaScript click if regular click fails
                        try:
                            self.driver.execute_script("arguments[0].click();", post_button)
                            logging.info(f"Successfully clicked post button using JS with selector: {selector}")
                            break
                        except Exception as e:
                            logging.warning(f"JS post button click failed for selector {selector}: {str(e)}")
                            continue
                except Exception as e:
                    logging.warning(f"Post button selector {selector} failed: {str(e)}")
                    continue
            
            # Wait for confirmation that comment was posted
            time.sleep(3)
            
            logging.info(f"Comment posted: {comment}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to post comment: {str(e)}")
            return False
    
    def countdown_sleep(self, total_seconds):
        """
        Sleep with countdown notifications at exact minute marks
        
        Args:
            total_seconds (float): Total time to sleep in seconds
        """
        # Convert to integer for easier display
        total_seconds_int = int(total_seconds)
        
        # Calculate minutes and seconds for display
        initial_minutes = total_seconds_int // 60
        initial_seconds = total_seconds_int % 60
        
        # Log the total waiting time with exact seconds
        time_display = f"{initial_minutes} minutes and {initial_seconds} seconds" if initial_minutes > 0 else f"{initial_seconds} seconds"
        print(f"\n⏳ Waiting for {time_display} ({total_seconds_int} seconds) until next comment...")
        logging.info(f"Started countdown: {time_display} ({total_seconds_int} seconds)")
        
        start_time = time.time()
        elapsed = 0
        
        # Calculate minute thresholds for notifications (7 min, 6 min, 5 min, etc.)
        minute_thresholds = []
        for i in range(initial_minutes, 0, -1):
            minute_thresholds.append(i * 60)
        
        # Keep track of which thresholds we've already notified for
        notified_thresholds = set()
        
        while elapsed < total_seconds:
            # Sleep in small increments
            time.sleep(1)
            elapsed = time.time() - start_time
            remaining = total_seconds - elapsed
            
            # Check if we've crossed any minute threshold
            for threshold in minute_thresholds:
                if remaining <= threshold and threshold not in notified_thresholds:
                    # We just crossed this minute threshold
                    minutes = threshold // 60
                    
                    # Create minute notification at exact threshold
                    print(f"⏰ {minutes} minutes remaining ({threshold} seconds)")
                    logging.info(f"Countdown notification: {minutes} minutes remaining ({threshold} seconds)")
                    
                    # Mark this threshold as notified
                    notified_thresholds.add(threshold)
                    
                    # No need to check other thresholds this iteration
                    break
    
    def run_comment_sequence(self, mentions_file, number_of_tags=1, time_delay=450, loop_forever=True):
        """
        Run the comment sequence using mentions from the file
        
        Args:
            mentions_file (str): Path to the mentions file
            number_of_tags (int): Number of mentions to use per comment
            time_delay (int): Delay between comments in seconds
            loop_forever (bool): If True, will loop through the mentions list indefinitely
        """
        # Keep track of cycles completed
        cycle_count = 0
        # Store the original mentions list for wrapping
        all_mentions = []
        # Position to start next cycle from
        next_start_position = 0
        
        while True:
            # Only load mentions from file on the first run or if we don't have them already
            if not all_mentions:
                all_mentions = self.load_mentions(mentions_file)
                if not all_mentions:
                    logging.error("No mentions loaded, exiting...")
                    return
            
            cycle_count += 1
            if cycle_count > 1:
                print(f"\n🔄 Starting cycle #{cycle_count} through the mentions list")
                logging.info(f"Starting cycle #{cycle_count} through the mentions list")
            
            try:
                # For continuous operation with wrap-around at end of list
                mentions_count = len(all_mentions)
                logging.info(f"Working with {mentions_count} total mentions, starting at position {next_start_position}")
                
                # Number of complete batches we can make
                total_batches = (mentions_count + number_of_tags - 1) // number_of_tags
                
                # Create a circular version of the mentions list to handle wrap-around
                # This duplicates the list so we can easily handle the wrap-around case
                circular_mentions = all_mentions + all_mentions
                
                # Process mentions in batches, starting from the next_start_position
                for batch_index in range(total_batches):
                    # Calculate the start index for this batch
                    start_idx = (next_start_position + batch_index * number_of_tags) % mentions_count
                    
                    # Get the current batch of mentions, wrapping around if needed
                    batch = circular_mentions[start_idx:start_idx + number_of_tags]
                    
                    # Show progress
                    current_batch = batch_index + 1
                    
                    if cycle_count > 1:
                        print(f"\n🔄 Posting batch {current_batch}/{total_batches} (cycle #{cycle_count})")
                        logging.info(f"Posting batch {current_batch}/{total_batches} (cycle #{cycle_count})")
                    else:
                        print(f"\n🔄 Posting batch {current_batch}/{total_batches}")
                        logging.info(f"Posting batch {current_batch}/{total_batches}")
                    
                    # Log which mentions we're using
                    mention_indices = [(start_idx + i) % mentions_count for i in range(len(batch))]
                    logging.info(f"Using mentions at indices: {mention_indices} - {batch}")
                    
                    # Post the comment
                    success = self.comment_with_mentions(batch)
                    
                    if success:
                        print(f"✅ Successfully posted batch {current_batch}")
                        logging.info(f"Successfully posted batch {current_batch}")
                        
                        # Update the next start position for the next cycle
                        next_start_position = (start_idx + number_of_tags) % mentions_count
                        
                        # Only wait if there are more batches to process or if we're looping forever
                        more_batches = batch_index < total_batches - 1
                        if more_batches or loop_forever:
                            # Add random variation to the delay time (±100%)
                            variation = random.uniform(1, 2)
                            actual_delay = time_delay * variation
                            
                            # Use countdown timer instead of simple sleep
                            self.countdown_sleep(actual_delay)
                    else:
                        print(f"❌ Failed to post batch {current_batch}, will try the next batch")
                        logging.error(f"Failed to post batch {current_batch}, will try the next batch")
                        # Update the next start position for the next cycle
                        next_start_position = (start_idx + number_of_tags) % mentions_count
                        # Wait for a shorter time before retrying
                        print(f"⏳ Waiting 30 seconds before trying next batch...")
                        time.sleep(30)
                
                print(f"\n🎉 Completed all {total_batches} batches in cycle #{cycle_count}!")
                logging.info(f"Completed all {total_batches} batches in cycle #{cycle_count}")
                logging.info(f"Next cycle will start at position {next_start_position}")
                
                # If not looping forever, break out of the while loop
                if not loop_forever:
                    break
                    
            except Exception as e:
                logging.error(f"Error in comment sequence: {str(e)}")
                # If an error occurs, wait a bit and continue with the loop if we're looping forever
                if loop_forever:
                    print(f"⚠️ Error occurred, waiting 60 seconds before continuing...")
                    time.sleep(60)
                else:
                    break


if __name__ == "__main__":
    # Configuration
    MENTIONS_FILE = "hashtags.txt"  # Your file with @ mentions
    NUMBER_OF_TAGS = 3              # Number of mentions per comment
    TIME_DELAY = 300                # 5 minutes between comments
    LOOP_FOREVER = True             # Set to True to keep cycling through the mentions indefinitely
    
    # Instructions for starting Chrome with debugging port
    print("============================================================")
    print("📱 INSTAGRAM COMMENT BOT")
    print("============================================================")
    print("Before running this script, start Chrome with remote debugging enabled:")
    print("1. Close all Chrome windows")
    print("2. Run this command in a new Command Prompt window:")
    print('   "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" --remote-debugging-port=9222')
    print("3. Log into Instagram manually and navigate to the post you want to comment on")
    print("4. Then come back here and press Enter to continue...")
    input("Press Enter when ready...")
    
    # Create and run the bot
    bot = InstagramBot()
    bot.run_comment_sequence(MENTIONS_FILE, NUMBER_OF_TAGS, TIME_DELAY, LOOP_FOREVER)
    
    print("\n============================================================")
    print("✅ Finished commenting sequence.")
    print("Note: Browser will remain open. You can close it manually.")
    print("============================================================")