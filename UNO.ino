#include <avr/io.h>
#include <avr/interrupt.h>
#include <avr/delay.h>
#include <avr/sleep.h>
#define F_CPU 16000000UL                  // Set the clock frequency to 16 MHz for delay functions
#define USART_BAUDRATE 115200             // Set the baud rate for USART communication
#define UBRR0_VALUE 8                     // UBRR value for 115200 baud rate at 16 MHz clock

void init_USART0_module(void) {
  UBRR0H = (uint8_t)(UBRR0_VALUE >> 8);   // Set high byte of UBRR value
  UBRR0L = (uint8_t)UBRR0_VALUE;          // Set low byte of UBRR value
  UCSR0C |= (1<<UCSZ01) | (1<<UCSZ00);    // Set the data frame format to 8 data bits, 1 stop bit
  UCSR0B |= (1<<TXEN0);                   // Enable the transmitter
}

void USART0_Send(uint8_t data) {
  while (!(UCSR0A & (1<<UDRE0)));         // Wait until the data register is empty
  UDR0 = data;                            // Send the data
}

void SLEEP_DISABLE(void) {
  SMCR &= 0xFE;                           // Clear the sleep enable (SE) bit to disable sleep mode
}

void SLEEP_INITIALIZE(void) {
  SMCR = 0x05;                            // Set the sleep mode to power-down mode (sleep on external interrupt)
}

int main(void) {
  DDRD = 0xE3;             // Binary: 11100011
  PORTD = 0x00;            // Clear all output pins on PORTD
  PCICR = 0x04;            // Enable pin change interrupt for PORTD (PCINT23:16)
  PCMSK2 = 0x10;           // Enable PCINT20 (PD4) for pin change interrupts
  EICRA = 0x0A;            // Set INT0, INT1 to trigger on falling edge
  EIMSK = 0x03;            // Enable external interrupts for INT0 and INT1
  init_USART0_module();    // Initialize USART communication
  sei();                   // Enable global interrupts
  while (1) {
    SLEEP_INITIALIZE();    // Set the microcontroller into power-down sleep mode
    sleep_cpu();           // Put the CPU into sleep mode
    SLEEP_DISABLE();       // Disable sleep mode upon wakeup from interrupt
    _delay_ms(100);        // Delay for 100 ms to debounce 
  }
}

ISR(INT0_vect) {
  static unsigned char i;  // Static variable to hold the value of pin state
  _delay_ms(100);          // Delay for 100 ms to debounce the input
  i = PIND & 0x04;         // Read PD2 (bit 2 of PIND)
  i = i >> 2;              // Shift right by 2 to isolate the bit
  if (i == 0) {            // If PD2 is LOW, indicating interrupt triggered
    Serial.println(1);     // Send the value 1 via serial communication
  } EIFR = 1 << INTF0;     // Clear the interrupt flag for INT0
}

ISR(INT1_vect) {
  static unsigned char i;  // Static variable to hold the value of pin state
  _delay_ms(100);          // Delay for 100 ms to debounce the input
  i = PIND & 0x08;         // Read PD3 (bit 3 of PIND)
  i = i >> 3;              // Shift right by 3 to isolate the bit
  if (i == 0) {            // If PD3 is LOW, indicating interrupt triggered
    Serial.println(5);     // Send the value 5 via serial communication
  } EIFR = 1 << INTF1;     // Clear the interrupt flag for INT1
}

ISR(PCINT2_vect) {
  static unsigned char i;  // Static variable to hold the value of pin state
  _delay_ms(100);          // Delay for 100 ms to debounce the input
  i = PIND & 0x10;         // Read PD4 (bit 4 of PIND)
  i = i >> 4;              // Shift right by 4 to isolate the bit
  if (i == 0) {            // If PD4 is LOW, indicating interrupt triggered
    Serial.println(10);    // Send the value 10 via serial communication
  } PCIFR = 1 << PCIF2;    // Clear the pin change interrupt flag for PCINT23:16
}