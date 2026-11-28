// Practising arrays

let fruits = ["Apple", "Banana", "Mango", "Orange"];

console.log("All fruits:", fruits);
console.log("First fruit:", fruits[0]);
console.log("Last fruit:", fruits[fruits.length - 1]);

// Adding elements

fruits.push("Grapes");
console.log("After adding:", fruits);

// Removing elements

fruits.pop();
console.log("After removing:", fruits);

// Looping through arrays

for (let i = 0; i < fruits.length; i++) {
    console.log(fruits[i]);
}

// Practising array methods

let numbers = [10, 20, 30, 40, 50];

let total = 0;

for (let i = 0; i < numbers.length; i++) {
    total = total + numbers[i];
}

console.log("Total:", total);
console.log("Array length:", numbers.length);

// Finding the largest number

let values = [12, 45, 7, 89, 23];
let largest = values[0];

for (let i = 1; i < values.length; i++) {
    if (values[i] > largest) {
        largest = values[i];
    }
}

console.log("Largest number:", largest);