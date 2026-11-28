// Practising variables and data types

let studentName = "Atharva";
let age = 22;
let isLearning = true;

console.log("Name:", studentName);
console.log("Age:", age);
console.log("Learning:", isLearning);

// Practising variables with different data types

let number1 = 10;
let number2 = 20;

let sum = number1 + number2;
let difference = number1 - number2;
let multiplication = number1 * number2;

console.log("Sum:", sum);
console.log("Difference:", difference);
console.log("Multiplication:", multiplication);

// Practising functions

function greetStudent(name) {
    return "Hello, " + name + "!";
}

console.log(greetStudent(studentName));

// Function to calculate square

function calculateSquare(number) {
    return number * number;
}

console.log("Square:", calculateSquare(5));

// Function to calculate total marks

function calculateTotal(m1, m2, m3) {
    return m1 + m2 + m3;
}

console.log("Total Marks:", calculateTotal(80, 75, 90));